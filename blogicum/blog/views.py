from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm
from .models import Bookmark, Category, Post


def feed(request, posts, **context):
    query = request.GET.get("q", "").strip()[:200]
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(text__icontains=query))
    page = Paginator(
        posts.with_details().annotate(comment_count=Count("comments")).order_by("-pub_date", "-pk"),
        9,
    )
    return render(
        request,
        "blog/index.html",
        {
            "page_obj": page.get_page(request.GET.get("page")),
            "categories": Category.objects.filter(is_published=True),
            "q": query,
            **context,
        },
    )


def index(request):
    return feed(request, Post.objects.published())


def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_published=True)
    return feed(request, Post.objects.published().filter(category=category), category=category)


def post_detail(request, id):
    posts = Post.objects.with_details()
    if request.user.is_authenticated:
        posts = posts.filter(Q(pk__in=Post.objects.published()) | Q(author=request.user))
    else:
        posts = posts.published()
    post = get_object_or_404(posts, pk=id)
    return render(
        request,
        "blog/detail.html",
        {
            "post": post,
            "comments": post.comments.select_related("author"),
            "comment_form": CommentForm(),
            "saved": request.user.is_authenticated
            and Bookmark.objects.filter(user=request.user, post=post).exists(),
        },
    )


@login_required
def post_create(request):
    form = PostForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        messages.success(request, "Запись сохранена.")
        return redirect(post)
    return render(request, "blog/form.html", {"form": form, "title": "Новая история"})


@login_required
def post_edit(request, id):
    post = get_object_or_404(Post, pk=id, author=request.user)
    form = PostForm(request.POST or None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Изменения сохранены.")
        return redirect(post)
    return render(request, "blog/form.html", {"form": form, "title": "Редактирование"})


@login_required
def post_delete(request, id):
    post = get_object_or_404(Post, pk=id, author=request.user)
    if request.method == "POST":
        post.delete()
        messages.success(request, "Запись удалена.")
        return redirect("blog:my_posts")
    return render(request, "blog/confirm_delete.html", {"post": post})


@login_required
def my_posts(request):
    return feed(request, Post.objects.filter(author=request.user), heading="Мои записи")


@login_required
def bookmarks(request):
    return feed(
        request,
        Post.objects.published().filter(bookmarks__user=request.user),
        heading="Избранное",
    )


@login_required
@require_POST
def bookmark_toggle(request, id):
    post = get_object_or_404(Post.objects.published(), pk=id)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, post=post)
    if not created:
        bookmark.delete()
    return redirect(post)


@login_required
@require_POST
def add_comment(request, id):
    post = get_object_or_404(Post.objects.published(), pk=id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    else:
        messages.error(request, "Комментарий должен содержать от 1 до 2000 символов.")
    return redirect(post)


@login_required
@require_POST
def delete_comment(request, id):
    comment = get_object_or_404(request.user.comments, pk=id)
    post = comment.post
    comment.delete()
    return redirect(post)


def register(request):
    if request.user.is_authenticated:
        return redirect("blog:index")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("blog:index")
    return render(request, "blog/form.html", {"form": form, "title": "Присоединиться"})
