from django.contrib.syndication.views import Feed

from .models import Post


class LatestPostsFeed(Feed):
    title = "Блогикум — новые истории"
    link = "/"
    description = "Записи о жизни, путешествиях и технологиях."

    def items(self):
        return Post.objects.published().with_details()[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.text[:500]

    def item_pubdate(self, item):
        return item.pub_date
