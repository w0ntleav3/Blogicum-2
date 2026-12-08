from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Bookmark, Category, Comment, Post


class AuthorOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.author_id == request.user.pk


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "title", "slug", "description"]


class PostSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)
    category = serializers.SlugRelatedField(
        slug_field="slug", queryset=Category.objects.filter(is_published=True)
    )

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "text",
            "author",
            "category",
            "location",
            "is_published",
            "pub_date",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)
    post = serializers.PrimaryKeyRelatedField(queryset=Post.objects.all())

    def get_fields(self):
        fields = super().get_fields()
        fields["post"].queryset = Post.objects.published()
        return fields

    class Meta:
        model = Comment
        fields = ["id", "post", "author", "text", "created_at"]
        read_only_fields = ["created_at"]

    def validate_post(self, post):
        if self.instance and self.instance.post_id != post.pk:
            raise serializers.ValidationError("нельзя перенести комментарий в другую запись")
        return post


class BookmarkResultSerializer(serializers.Serializer):
    saved = serializers.BooleanField()


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, AuthorOnly]
    filterset_fields = ["category__slug", "author__username"]
    search_fields = ["title", "text"]
    ordering_fields = ["pub_date", "created_at"]

    def get_queryset(self):
        posts = Post.objects.with_details()
        user = self.request.user
        if user.is_authenticated:
            return posts.filter(Q(pk__in=Post.objects.published()) | Q(author=user))
        return posts.published()

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @extend_schema(request=None, responses=BookmarkResultSerializer)
    @action(
        detail=True, methods=["post", "delete"], permission_classes=[permissions.IsAuthenticated]
    )
    def bookmark(self, request, pk=None):
        post = self.get_object()
        # даже автор не добавляет свой черновик в публичное избранное
        if not Post.objects.published().filter(pk=post.pk).exists():
            return Response(status=status.HTTP_404_NOT_FOUND)
        if request.method == "POST":
            Bookmark.objects.get_or_create(user=request.user, post=post)
            return Response({"saved": True})
        Bookmark.objects.filter(user=request.user, post=post).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses=PostSerializer(many=True))
    @action(detail=False, permission_classes=[permissions.IsAuthenticated])
    def saved(self, request):
        posts = self.filter_queryset(
            Post.objects.published().with_details().filter(bookmarks__user=request.user)
        )
        page = self.paginate_queryset(posts)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_published=True)
    serializer_class = CategorySerializer
    lookup_field = "slug"


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, AuthorOnly]
    filterset_fields = ["post"]

    def get_queryset(self):
        return Comment.objects.filter(post__in=Post.objects.published()).select_related(
            "author", "post"
        )

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class LoginTokenView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class RefreshTokenView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
