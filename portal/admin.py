from django.contrib import admin
from django.utils.html import format_html
from .models import Announcement, Course, Event, FacultyMember, PYQ, Semester, Subject

admin.site.site_header = 'Sanskaram University — Admin Portal'
admin.site.site_title = 'Sanskaram University Admin'
admin.site.index_title = 'Manage Academics, Events & Announcements'


class SemesterInline(admin.TabularInline):
    model = Semester
    extra = 1


class SubjectInline(admin.TabularInline):
    model = Subject
    extra = 1


class PYQInline(admin.TabularInline):
    model = PYQ
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'degree_level', 'total_semesters', 'display_order', 'is_active')
    list_filter = ('degree_level', 'is_active')
    list_editable = ('display_order', 'is_active')
    search_fields = ('name', 'short_description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SemesterInline]


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('course', 'number', 'title')
    list_filter = ('course',)
    search_fields = ('course__name', 'title')
    inlines = [SubjectInline]


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'semester', 'display_order', 'has_notes')
    list_filter = ('semester__course', 'semester')
    search_fields = ('name', 'code')
    inlines = [PYQInline]

    @admin.display(boolean=True, description='Notes PDF')
    def has_notes(self, obj):
        return bool(obj.notes_pdf)


@admin.register(PYQ)
class PYQAdmin(admin.ModelAdmin):
    list_display = ('subject', 'year', 'exam_type', 'question_paper_pdf')
    list_filter = ('year', 'exam_type', 'subject__semester__course', 'subject__semester')
    search_fields = ('subject__name', 'subject__code')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_date', 'is_featured', 'has_reference')
    list_filter = ('is_featured', 'event_date')
    list_editable = ('is_featured',)
    search_fields = ('title', 'description', 'reference_label')
    date_hierarchy = 'event_date'

    @admin.display(boolean=True, description='Reference')
    def has_reference(self, obj):
        return bool(obj.get_reference_link() or obj.reference_label)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('particular', 'published_date', 'is_featured', 'has_reference')
    list_filter = ('is_featured', 'published_date')
    list_editable = ('is_featured',)
    search_fields = ('particular', 'reference_label')
    date_hierarchy = 'published_date'

    @admin.display(boolean=True, description='Reference')
    def has_reference(self, obj):
        return bool(obj.get_reference_link() or obj.reference_label)


@admin.register(FacultyMember)
class FacultyMemberAdmin(admin.ModelAdmin):
    list_display = ('photo_preview', 'name', 'designation', 'photo', 'display_order', 'is_active')
    list_display_links = ('photo_preview', 'name')
    list_filter = ('is_active',)
    list_editable = ('photo', 'display_order', 'is_active')
    search_fields = ('name', 'designation')

    @admin.display(description='Preview')
    def photo_preview(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" style="width:42px;height:42px;object-fit:cover;border-radius:8px;" />',
                obj.photo.url,
            )
        return '—'
