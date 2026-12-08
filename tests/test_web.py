from io import StringIO
from unittest.mock import patch

import pytest
from blog.models import Bookmark, Comment, Post
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "url",
    [
        "/",
        "/pages/about/",
        "/pages/rules/",
        "/accounts/login/",
        "/signup/",
        "/api/docs/",
        "/api/schema/",
        "/feed/",
        "/health/",
    ],
)
def test_public_pages(client, url):
    assert client.get(url).status_code == 200


def test_feed_search_and_category(client, post):
    assert post.title in client.get("/").content.decode()
    assert client.get("/", {"q": "нет такого"}).context["page_obj"].paginator.count == 0
    assert client.get("/category/personal/").context["category"] == post.category
    assert client.get("/category/missing/").status_code == 404
    assert client.get("/", {"page": "nonsense"}).status_code == 200


def test_post_visibility(client, post, reader, author):
    assert client.get(post.get_absolute_url()).status_code == 200
    post.is_published = False
    post.save()
    assert client.get(post.get_absolute_url()).status_code == 404
    client.force_login(reader)
    assert client.get(post.get_absolute_url()).status_code == 404
    client.force_login(author)
    assert client.get(post.get_absolute_url()).status_code == 200
    assert client.get("/my/").context["page_obj"].paginator.count == 1


@pytest.mark.parametrize("url", ["/my/", "/bookmarks/", "/posts/new/"])
def test_private_pages_require_login(client, url):
    assert client.get(url).status_code == 302


def test_html_create_edit_delete(client, author, category):
    client.force_login(author)
    data = {
        "title": "Создала запись",
        "text": "Получилось",
        "category": category.pk,
        "pub_date": timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
        "is_published": True,
    }
    assert client.get("/posts/new/").status_code == 200
    assert client.post("/posts/new/", {"title": ""}).status_code == 200
    response = client.post("/posts/new/", data)
    assert response.status_code == 302
    post = Post.objects.get()
    assert post.author == author
    assert client.get(f"/posts/{post.pk}/edit/").status_code == 200
    assert (
        client.post(f"/posts/{post.pk}/edit/", {**data, "title": "Исправлено"}).status_code == 302
    )
    post.refresh_from_db()
    assert post.title == "Исправлено"
    assert client.get(f"/posts/{post.pk}/delete/").status_code == 200
    assert Post.objects.filter(pk=post.pk).exists()
    assert client.post(f"/posts/{post.pk}/delete/").status_code == 302
    assert not Post.objects.exists()


@pytest.mark.parametrize("action", ["edit", "delete"])
def test_other_user_cannot_edit_html(client, post, reader, action):
    client.force_login(reader)
    assert client.post(f"/posts/{post.pk}/{action}/", {"title": "Нет"}).status_code == 404


def test_comments_and_bookmarks(client, post, reader, author):
    client.force_login(reader)
    assert client.post(f"/posts/{post.pk}/comments/", {"text": "Спасибо"}).status_code == 302
    comment = Comment.objects.get()
    assert comment.author == reader
    assert client.get(f"/comments/{comment.pk}/delete/").status_code == 405
    client.force_login(author)
    assert client.post(f"/comments/{comment.pk}/delete/").status_code == 404
    client.force_login(reader)
    assert client.post(f"/comments/{comment.pk}/delete/").status_code == 302
    assert not Comment.objects.exists()
    assert client.post(f"/posts/{post.pk}/comments/", {"text": ""}).status_code == 302
    assert not Comment.objects.exists()
    assert client.get(f"/posts/{post.pk}/bookmark/").status_code == 405
    client.post(f"/posts/{post.pk}/bookmark/")
    assert Bookmark.objects.count() == 1
    assert client.get("/bookmarks/").context["page_obj"].paginator.count == 1
    client.post(f"/posts/{post.pk}/bookmark/")
    assert not Bookmark.objects.exists()


def test_register_login_logout(client):
    assert (
        client.post(
            "/signup/",
            {
                "username": "new-user",
                "password1": "Unusual-pass-2194",
                "password2": "Unusual-pass-2194",
            },
        ).status_code
        == 302
    )
    assert client.get("/my/").status_code == 200
    assert client.get("/signup/").status_code == 302
    assert client.get("/accounts/logout/").status_code == 405
    assert client.post("/accounts/logout/").status_code == 302
    assert client.get("/my/").status_code == 302
    assert (
        client.post(
            "/accounts/login/", {"username": "new-user", "password": "Unusual-pass-2194"}
        ).status_code
        == 302
    )


def test_csrf_required(post, reader):
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(reader)
    assert client.post(f"/posts/{post.pk}/bookmark/").status_code == 403


def test_feed_escapes_user_html(client, post):
    post.title = "<script>alert(1)</script>"
    post.text = "<img src=x onerror=alert(1)>"
    post.save()
    content = client.get(post.get_absolute_url()).content.decode()
    assert "<script>alert(1)</script>" not in content
    assert "&lt;script&gt;" in content
    assert "<img src=x" not in content


def test_health_failure(client):
    with patch("blogicum.health.cache.set", side_effect=ConnectionError("private secret")):
        response = client.get("/health/")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert b"private secret" not in response.content


def test_health_cache_read_failure(client):
    with patch("blogicum.health.cache.get", return_value=None):
        assert client.get("/health/").status_code == 503


def test_seed_demo_is_repeatable():
    output = StringIO()
    call_command("seed_demo", stdout=output)
    call_command("seed_demo", stdout=output)
    assert Post.objects.count() == 6
    assert not Post.objects.first().author.has_usable_password()


def test_html_pagination_and_constant_query_count(
    client, author, category, django_assert_num_queries
):
    Post.objects.bulk_create(
        [Post(title=str(i), text="x", author=author, category=category) for i in range(15)]
    )
    with django_assert_num_queries(3):
        response = client.get("/")
    assert len(response.context["page_obj"]) == 9
    assert len(client.get("/", {"page": 2}).context["page_obj"]) == 6
