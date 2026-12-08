from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    title = models.CharField("название", max_length=80)
    slug = models.SlugField(unique=True)
    description = models.TextField("описание", blank=True)
    is_published = models.BooleanField("опубликована", default=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "категория"
        verbose_name_plural = "категории"

    def __str__(self):
        return self.title


class PostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(
            is_published=True, category__is_published=True, pub_date__lte=timezone.now()
        )

    def with_details(self):
        return self.select_related("author", "category")


class Post(models.Model):
    title = models.CharField("заголовок", max_length=160)
    text = models.TextField("текст")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts"
    )
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="posts")
    location = models.CharField("место", max_length=120, blank=True)
    is_published = models.BooleanField("опубликовать", default=True)
    pub_date = models.DateTimeField("дата публикации", default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-pub_date", "-pk"]
        indexes = [models.Index(fields=["is_published", "-pub_date"], name="post_feed_idx")]
        verbose_name = "публикация"
        verbose_name_plural = "публикации"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blog:post_detail", args=[self.pk])


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    text = models.TextField("комментарий", max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return self.text[:60]


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="unique_user_bookmark")
        ]
