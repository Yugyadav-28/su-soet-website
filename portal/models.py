from django.db import models
from django.utils.text import slugify


class Course(models.Model):
    DEGREE_CHOICES = [
        ('UG', 'Undergraduate'),
        ('PG', 'Postgraduate'),
    ]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    degree_level = models.CharField(max_length=2, choices=DEGREE_CHOICES, default='UG')
    total_semesters = models.PositiveSmallIntegerField(default=8)
    short_description = models.CharField(max_length=240, blank=True)
    about_course = models.TextField(help_text='Detailed description shown on the course page.')
    syllabus_pdf = models.FileField(upload_to='syllabi/', blank=True, null=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Semester(models.Model):
    course = models.ForeignKey(Course, related_name='semesters', on_delete=models.CASCADE)
    number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['number']
        unique_together = ('course', 'number')

    def save(self, *args, **kwargs):
        if not self.title:
            self.title = f'Semester {self.number}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.course.name} - {self.title}'


class Subject(models.Model):
    semester = models.ForeignKey(Semester, related_name='subjects', on_delete=models.CASCADE)
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=30, blank=True)
    notes_pdf = models.FileField(upload_to='notes/', blank=True, null=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        if self.code:
            return f'{self.code} - {self.name}'
        return self.name


class PYQ(models.Model):
    EXAM_TYPE_CHOICES = [
        ('mid_term_1', 'Mid-Term 1'),
        ('mid_term_2', 'Mid-Term 2'),
        ('end_term', 'End-Term'),
    ]

    subject = models.ForeignKey(Subject, related_name='pyqs', on_delete=models.CASCADE)
    year = models.PositiveIntegerField()
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES)
    question_paper_pdf = models.FileField(upload_to='pyqs/')

    class Meta:
        verbose_name = 'PYQ'
        verbose_name_plural = 'PYQs'
        ordering = ['-year', 'exam_type']
        unique_together = ('subject', 'year', 'exam_type')

    def __str__(self):
        return f'{self.subject.name} ({self.year} - {self.get_exam_type_display()})'


class Event(models.Model):
    title = models.CharField(max_length=200)
    event_date = models.DateField()
    image = models.ImageField(upload_to='events/', blank=True, null=True)
    description = models.TextField(blank=True)
    reference_label = models.CharField(
        max_length=150,
        blank=True,
        help_text='Display label for the reference (e.g., Official Circular / Event Brochure).',
    )
    reference_url = models.URLField(blank=True, help_text='Optional external reference URL.')
    reference_pdf = models.FileField(
        upload_to='event_refs/',
        blank=True,
        null=True,
        help_text='Optional reference PDF document.',
    )
    is_featured = models.BooleanField(default=True, help_text='Show in the home page Events box.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-event_date', '-created_at']

    def get_reference_link(self):
        if self.reference_pdf:
            return self.reference_pdf.url
        if self.reference_url:
            return self.reference_url
        return None

    def __str__(self):
        return self.title


class Announcement(models.Model):
    particular = models.CharField(max_length=255)
    published_date = models.DateField()
    reference_label = models.CharField(
        max_length=150,
        blank=True,
        help_text='Display label for the reference (e.g., Notice PDF / Official Portal).',
    )
    reference_url = models.URLField(blank=True, help_text='Optional external reference URL.')
    reference_pdf = models.FileField(
        upload_to='announcement_refs/',
        blank=True,
        null=True,
        help_text='Optional reference PDF document.',
    )
    is_featured = models.BooleanField(default=True, help_text='Show in the home page Announcements box.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-published_date', '-created_at']

    def get_reference_link(self):
        if self.reference_pdf:
            return self.reference_pdf.url
        if self.reference_url:
            return self.reference_url
        return None

    def __str__(self):
        return f'{self.published_date}: {self.particular}'


class FacultyMember(models.Model):
    name = models.CharField(max_length=150)
    designation = models.CharField(max_length=180)
    photo = models.ImageField(upload_to='faculty/', blank=True, null=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Faculty Member'
        verbose_name_plural = 'People / Faculty'
        ordering = ['display_order', 'name']

    def __str__(self):
        return f'{self.name} — {self.designation}'
