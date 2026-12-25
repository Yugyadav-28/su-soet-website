import datetime

from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse

from portal.models import Announcement, Course, Event, FacultyMember, PYQ, Semester, Subject


class PortalViewsTests(TestCase):
    def setUp(self):
        self.ug_course = Course.objects.create(
            name='B.Tech CSE',
            degree_level='UG',
            total_semesters=8,
            short_description='UG Computer Science',
            about_course='Detailed UG CSE description.',
            syllabus_pdf=ContentFile(b'%PDF-1.4\n%%EOF', name='cse_syllabus.pdf'),
            is_active=True,
        )
        self.pg_course = Course.objects.create(
            name='M.Tech CSE',
            degree_level='PG',
            total_semesters=4,
            short_description='PG Computer Science',
            about_course='Detailed PG CSE description.',
            is_active=True,
        )
        self.inactive_course = Course.objects.create(
            name='Archived Course',
            degree_level='UG',
            total_semesters=8,
            about_course='Hidden',
            is_active=False,
        )

        self.sem1 = Semester.objects.create(course=self.ug_course, number=1)
        self.subj1 = Subject.objects.create(
            semester=self.sem1,
            name='Subject 1',
            code='CSE-101',
            notes_pdf=ContentFile(b'%PDF-1.4\n%%EOF', name='subj1_notes.pdf'),
        )
        self.pyq_end = PYQ.objects.create(
            subject=self.subj1,
            year=2025,
            exam_type='end_term',
            question_paper_pdf=ContentFile(b'%PDF-1.4\n%%EOF', name='subj1_2025_end.pdf'),
        )
        self.pyq_mid1 = PYQ.objects.create(
            subject=self.subj1,
            year=2025,
            exam_type='mid_term_1',
            question_paper_pdf=ContentFile(b'%PDF-1.4\n%%EOF', name='subj1_2025_m1.pdf'),
        )

        self.event = Event.objects.create(
            title='Star Night 2026',
            event_date=datetime.date(2026, 2, 24),
            description='Annual cultural night.',
            reference_label='Event Circular',
            reference_url='https://example.com/star-night',
            is_featured=True,
        )
        self.announcement = Announcement.objects.create(
            particular='Result declared on 15th June 2026',
            published_date=datetime.date(2026, 6, 14),
            reference_label='Result PDF',
            reference_pdf=ContentFile(b'%PDF-1.4\n%%EOF', name='result.pdf'),
            is_featured=True,
        )

    def test_home_page_shows_events_and_announcements(self):
        resp = self.client.get(reverse('portal:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'EVENTS')
        self.assertContains(resp, 'ANNOUNCEMENTS')
        self.assertContains(resp, 'Star Night 2026')
        self.assertContains(resp, 'Result declared on 15th June 2026')
        self.assertContains(resp, 'View all Events')
        self.assertContains(resp, 'View all Announcements')

    def test_academics_list_filters_inactive_courses(self):
        resp = self.client.get(reverse('portal:academics_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'B.Tech CSE')
        self.assertContains(resp, 'M.Tech CSE')
        self.assertNotContains(resp, 'Archived Course')

    def test_course_detail_page(self):
        resp = self.client.get(reverse('portal:course_detail', args=[self.ug_course.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'About the Course')
        self.assertContains(resp, 'Explore Syllabus (PDF)')
        self.assertContains(resp, 'Find Notes')
        self.assertContains(resp, 'Find PYQs')

    def test_course_notes_page(self):
        resp = self.client.get(reverse('portal:course_notes', args=[self.ug_course.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Semester 1')
        self.assertContains(resp, 'Subject 1')
        self.assertContains(resp, 'View')

    def test_course_pyqs_page(self):
        resp = self.client.get(reverse('portal:course_pyqs', args=[self.ug_course.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Semester 1')
        self.assertContains(resp, 'Academic Year 2025')
        self.assertContains(resp, 'End-Term — View')
        self.assertContains(resp, 'Mid-Term 1 — View')
        self.assertContains(resp, 'Mid-Term 2: N/A')

    def test_events_and_announcements_pages(self):
        ev_resp = self.client.get(reverse('portal:events_list'))
        self.assertEqual(ev_resp.status_code, 200)
        self.assertContains(ev_resp, 'EVENTS @SANSKARAM')
        self.assertContains(ev_resp, 'Event Circular')

        ann_resp = self.client.get(reverse('portal:announcements_list'))
        self.assertEqual(ann_resp.status_code, 200)
        self.assertContains(ann_resp, 'ANNOUNCEMENTS')
        self.assertContains(ann_resp, 'Result declared on 15th June 2026')
        self.assertContains(ann_resp, 'View')

    def test_admin_login_accessible(self):
        resp = self.client.get('/admin/login/')
        self.assertEqual(resp.status_code, 200)

    def test_people_list_page(self):
        FacultyMember.objects.create(
            name='Prof. Ganesh Kumar Dixit',
            designation='Professor, Dean of SOET',
            is_active=True,
        )
        FacultyMember.objects.create(
            name='Hidden Faculty',
            designation='Professor',
            is_active=False,
        )
        resp = self.client.get(reverse('portal:people_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Prof. Ganesh Kumar Dixit')
        self.assertContains(resp, 'Professor, Dean of SOET')
        self.assertNotContains(resp, 'Hidden Faculty')
