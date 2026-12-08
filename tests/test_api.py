from datetime import timedelta

import pytest
from blog.models import Bookmark, Comment, Post
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def payload(category):
    return {"title": "Из API", "text": "Привет!", "category": category.slug}


def test_public_feed_search_and_category(api, post):
    response = api.get("/api/v1/posts/", {"search": "Маленькая", "category__slug": "personal"})
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["author"] == "karina"
    assert api.get("/api/v1/categories/personal/").data["title"] == "Личное"


def test_anonymous_cannot_write(api, category):
    assert api.post("/api/v1/posts/", payload(category)).status_code == 401


def test_create_assigns_current_author(api, reader, author, category):
    api.force_authenticate(reader)
    data = {**payload(category), "author": author.username}
    response = api.post("/api/v1/posts/", data)
    assert response.status_code == 201
    assert Post.objects.get(pk=response.data["id"]).author == reader


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_other_user_cannot_modify_post(api, reader, post, method):
    api.force_authenticate(reader)
    assert getattr(api, method)(f"/api/v1/posts/{post.pk}/", {"title": "Чужая"}).status_code == 403
    post.refresh_from_db()
    assert post.title == "Маленькая история"


def test_owner_can_edit_and_delete(api, author, post):
    api.force_authenticate(author)
    url = f"/api/v1/posts/{post.pk}/"
    assert api.patch(url, {"title": "Новое"}).status_code == 200
    assert api.delete(url).status_code == 204


@pytest.mark.parametrize("kind", ["draft", "future", "hidden"])
def test_private_post_is_only_visible_to_owner(api, post, reader, author, kind):
    if kind == "draft":
        post.is_published = False
    elif kind == "future":
        post.pub_date = timezone.now() + timedelta(days=2)
    else:
        post.category.is_published = False
        post.category.save()
    post.save()
    url = f"/api/v1/posts/{post.pk}/"
    assert api.get(url).status_code == 404
    api.force_authenticate(reader)
    assert api.get(url).status_code == 404
    assert api.get("/api/v1/posts/").data["count"] == 0
    api.force_authenticate(author)
    assert api.get(url).status_code == 200
    assert api.post(url + "bookmark/").status_code == 404


def test_comment_author_and_permissions(api, post, reader, author):
    api.force_authenticate(reader)
    response = api.post("/api/v1/comments/", {"post": post.pk, "text": "Хорошо!"})
    assert response.status_code == 201
    url = f"/api/v1/comments/{response.data['id']}/"
    api.force_authenticate(author)
    assert api.patch(url, {"text": "Изменено"}).status_code == 403
    assert api.delete(url).status_code == 403
    api.force_authenticate(reader)
    assert api.patch(url, {"text": "Отлично!"}).status_code == 200
    assert api.get("/api/v1/comments/", {"post": post.pk}).data["count"] == 1
    assert api.delete(url).status_code == 204


def test_cannot_comment_private_post_or_move_comment(api, post, reader):
    api.force_authenticate(reader)
    comment = Comment.objects.create(post=post, author=reader, text="x")
    other = Post.objects.create(
        author=post.author, category=post.category, title="Другая", text="x"
    )
    assert api.patch(f"/api/v1/comments/{comment.pk}/", {"post": other.pk}).status_code == 400
    post.is_published = False
    post.save()
    assert api.post("/api/v1/comments/", {"post": post.pk, "text": "x"}).status_code == 400
    assert api.get(f"/api/v1/comments/{comment.pk}/").status_code == 404


@pytest.mark.parametrize("text", ["", " ", "x" * 2001])
def test_invalid_comment(api, reader, post, text):
    api.force_authenticate(reader)
    assert api.post("/api/v1/comments/", {"post": post.pk, "text": text}).status_code == 400


def test_bookmark_is_idempotent_and_private(api, post, reader, author):
    api.force_authenticate(reader)
    url = f"/api/v1/posts/{post.pk}/bookmark/"
    assert api.post(url).data == {"saved": True}
    assert api.post(url).status_code == 200
    assert Bookmark.objects.count() == 1
    assert api.get("/api/v1/posts/saved/").data["count"] == 1
    api.force_authenticate(author)
    assert api.get("/api/v1/posts/saved/").data["count"] == 0
    api.force_authenticate(reader)
    assert api.delete(url).status_code == 204
    assert not Bookmark.objects.exists()


def test_jwt_rotation_and_logout(api, reader):
    response = api.post(
        "/api/v1/auth/token/", {"username": "reader", "password": "another-password-42"}
    )
    assert response.status_code == 200
    tokens = response.data
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    assert api.get("/api/v1/posts/saved/").status_code == 200
    rotated = api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]})
    assert rotated.status_code == 200
    assert api.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]}).status_code == 401
    assert api.post("/api/v1/auth/logout/", {"refresh": rotated.data["refresh"]}).status_code == 200
    assert (
        api.post("/api/v1/auth/refresh/", {"refresh": rotated.data["refresh"]}).status_code == 401
    )


def test_token_login_is_throttled(api, reader):
    for _ in range(10):
        assert (
            api.post("/api/v1/auth/token/", {"username": "reader", "password": "bad"}).status_code
            == 401
        )
    assert (
        api.post("/api/v1/auth/token/", {"username": "reader", "password": "bad"}).status_code
        == 429
    )


def test_session_auth_requires_csrf(post, reader):
    api = APIClient(enforce_csrf_checks=True)
    api.force_login(reader)
    assert api.post("/api/v1/posts/", payload(post.category)).status_code == 403


def test_api_pagination_and_no_n_plus_one(api, author, category, django_assert_num_queries):
    Post.objects.bulk_create(
        [Post(title=f"Запись {i}", text="x", author=author, category=category) for i in range(15)]
    )
    with django_assert_num_queries(2):
        response = api.get("/api/v1/posts/")
    assert response.data["count"] == 15
    assert len(response.data["results"]) == 12
    assert response.data["next"]


def test_inactive_user_cannot_get_tokens(api, reader):
    reader.is_active = False
    reader.save()
    assert (
        api.post(
            "/api/v1/auth/token/", {"username": "reader", "password": "another-password-42"}
        ).status_code
        == 401
    )
    assert get_user_model().objects.count() == 1
