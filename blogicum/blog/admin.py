from django.contrib import admin

from .models import Bookmark, Category, Comment, Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "category", "is_published", "pub_date"]
    list_filter = ["is_published", "category", "pub_date"]
    search_fields = ["title", "text", "author__username"]
    list_select_related = ["author", "category"]
    autocomplete_fields = ["author", "category"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["title", "slug", "is_published"]
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ["title"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["id", "author", "post", "created_at"]
    search_fields = ["text"]
    list_select_related = ["author", "post"]


admin.site.register(Bookmark)
admin.site.site_header = "Блогикум"
