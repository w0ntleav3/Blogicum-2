from datetime import timedelta

import pytest
from blog.models import Bookmark, Category, Comment, Post
from django.db import IntegrityError, transaction
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_published_excludes_drafts_future_and_hidden_category(post, author, category):
    Post.objects.create(
        title="draft", text="x", author=author, category=category, is_published=False
    )
    Post.objects.create(
        title="future",
        text="x",
        author=author,
        category=category,
        pub_date=timezone.now() + timedelta(days=1),
    )
    hidden = Category.objects.create(title="hidden", slug="hidden", is_published=False)
    Post.objects.create(title="hidden", text="x", author=author, category=hidden)
    assert list(Post.objects.published()) == [post]


def test_bookmarks_are_unique(post, reader):
    Bookmark.objects.create(user=reader, post=post)
    with pytest.raises(IntegrityError), transaction.atomic():
        Bookmark.objects.create(user=reader, post=post)


def test_model_labels_and_url(post, reader):
    comment = Comment.objects.create(post=post, author=reader, text="Здорово!")
    assert str(post) == post.title
    assert str(post.category) == "Личное"
    assert str(comment) == "Здорово!"
    assert post.get_absolute_url() == f"/posts/{post.pk}/"


def test_delete_cascades(post, reader):
    Bookmark.objects.create(user=reader, post=post)
    Comment.objects.create(post=post, author=reader, text="x")
    post.delete()
    assert not Bookmark.objects.exists()
    assert not Comment.objects.exists()
