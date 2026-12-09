from django.contrib import admin

from .models import Comment, Post, SupportInquiry

admin.site.register(Post)
admin.site.register(Comment)


@admin.register(SupportInquiry)
class SupportInquiryAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "author", "created_at"]
    list_filter = ["category"]
    readonly_fields = ["author", "category", "title", "body", "created_at"]
