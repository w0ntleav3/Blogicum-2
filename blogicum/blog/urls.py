from django.urls import path

from . import views

app_name = "blog"
urlpatterns = [
    path("", views.index, name="index"),
    path("posts/new/", views.post_create, name="post_create"),
    path("posts/<int:id>/", views.post_detail, name="post_detail"),
    path("posts/<int:id>/edit/", views.post_edit, name="post_edit"),
    path("posts/<int:id>/delete/", views.post_delete, name="post_delete"),
    path("posts/<int:id>/comments/", views.add_comment, name="add_comment"),
    path("posts/<int:id>/bookmark/", views.bookmark_toggle, name="bookmark_toggle"),
    path("comments/<int:id>/delete/", views.delete_comment, name="delete_comment"),
    path("category/<slug:category_slug>/", views.category_posts, name="category_posts"),
    path("my/", views.my_posts, name="my_posts"),
    path("bookmarks/", views.bookmarks, name="bookmarks"),
    path("signup/", views.register, name="register"),
]
