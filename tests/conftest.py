import pytest
from blog.models import Category, Post
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()


@pytest.fixture
def author(db):
    return get_user_model().objects.create_user(username="karina", password="a-strong-password-42")


@pytest.fixture
def reader(db):
    return get_user_model().objects.create_user(username="reader", password="another-password-42")


@pytest.fixture
def category(db):
    return Category.objects.create(title="Личное", slug="personal")


@pytest.fixture
def post(author, category):
    return Post.objects.create(
        title="Маленькая история", text="Текст записи", author=author, category=category
    )


@pytest.fixture
def api():
    return APIClient()
