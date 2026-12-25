from django.shortcuts import get_object_or_404, render
from .models import Announcement, Course, Event, FacultyMember


def home(request):
    events = Event.objects.filter(is_featured=True)[:5]
    announcements = Announcement.objects.filter(is_featured=True)[:5]
    dean = FacultyMember.objects.filter(is_active=True, designation__icontains='Dean').first()
    return render(
        request,
        'portal/home.html',
        {
            'events': events,
            'announcements': announcements,
            'dean': dean,
        },
    )


def academics_list(request):
    courses = Course.objects.filter(is_active=True)
    return render(request, 'portal/academics_list.html', {'courses': courses})


def course_detail(request, slug):
    course = get_object_or_404(Course, slug=slug, is_active=True)
    return render(request, 'portal/course_detail.html', {'course': course})


def course_notes(request, slug):
    course = get_object_or_404(Course, slug=slug, is_active=True)
    semesters = course.semesters.prefetch_related('subjects').all()
    return render(
        request,
        'portal/course_notes.html',
        {
            'course': course,
            'semesters': semesters,
        },
    )


def course_pyqs(request, slug):
    course = get_object_or_404(Course, slug=slug, is_active=True)
    semesters = course.semesters.prefetch_related('subjects__pyqs').all()

    exam_order = ['end_term', 'mid_term_1', 'mid_term_2']
    exam_labels = {
        'end_term': 'End-Term',
        'mid_term_1': 'Mid-Term 1',
        'mid_term_2': 'Mid-Term 2',
    }

    semester_data = []
    for sem in semesters:
        subjects = list(sem.subjects.all())
        years = sorted(
            {pyq.year for subj in subjects for pyq in subj.pyqs.all()},
            reverse=True,
        )
        year_blocks = []
        for yr in years:
            subj_rows = []
            for subj in subjects:
                pyqs_by_type = {p.exam_type: p for p in subj.pyqs.all() if p.year == yr}
                if pyqs_by_type:
                    exams = [
                        {
                            'label': exam_labels[etype],
                            'pyq': pyqs_by_type.get(etype),
                        }
                        for etype in exam_order
                    ]
                    subj_rows.append({'subject': subj, 'exams': exams})
            if subj_rows:
                year_blocks.append({'year': yr, 'subjects': subj_rows})
        semester_data.append({'semester': sem, 'year_blocks': year_blocks})

    return render(
        request,
        'portal/course_pyqs.html',
        {
            'course': course,
            'semester_data': semester_data,
        },
    )


def events_list(request):
    events = Event.objects.all()
    return render(request, 'portal/events_list.html', {'events': events})


def announcements_list(request):
    announcements = Announcement.objects.all()
    return render(request, 'portal/announcements_list.html', {'announcements': announcements})


def people_list(request):
    faculty = FacultyMember.objects.filter(is_active=True)
    return render(request, 'portal/people_list.html', {'faculty': faculty})
