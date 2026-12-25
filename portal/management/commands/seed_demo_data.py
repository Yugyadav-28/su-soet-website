import datetime
import io
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from portal.models import Announcement, Course, Event, FacultyMember, PYQ, Semester, Subject


def build_minimal_pdf(title_text: str) -> bytes:
    """Create a valid single-page PDF containing title_text."""
    safe_text = (
        title_text.replace('\\', '\\\\')
        .replace('(', '\\(')
        .replace(')', '\\)')
    )
    stream = f'BT /F1 16 Tf 50 740 Td ({safe_text}) Tj ET'.encode('latin-1', 'replace')
    objects = [
        b'1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n',
        b'2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n',
        (
            b'3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
            b'/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n'
        ),
        (
            f'4 0 obj\n<< /Length {len(stream)} >>\nstream\n'.encode('ascii')
            + stream
            + b'\nendstream\nendobj\n'
        ),
        b'5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n',
    ]

    pdf = bytearray(b'%PDF-1.4\n')
    offsets = []
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode('ascii'))
    for off in offsets:
        pdf.extend(f'{off:010d} 00000 n \n'.encode('ascii'))
    pdf.extend(
        (
            f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n'
            f'startxref\n{xref_pos}\n%%EOF\n'
        ).encode('ascii')
    )
    return bytes(pdf)


def build_placeholder_png(width: int, height: int, bg_rgb: tuple, label: str) -> bytes:
    """Create a simple PNG image with a solid background and centered text."""
    img = Image.new('RGB', (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(8, 8), (width - 9, height - 9)], outline=(234, 181, 72), width=3)
    draw.text((24, height // 2 - 8), label, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


class Command(BaseCommand):
    help = 'Seed demo courses, semesters, subjects, PYQs, events, announcements, and admin user.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reupload',
            action='store_true',
            help='Re-upload all demo PDFs and images to the configured storage backend (e.g., Supabase S3).',
        )

    def handle(self, *args, **options):
        self.reupload = options['reupload']
        self._ensure_superuser()
        self._seed_faculty()
        self._seed_courses()
        self._seed_events()
        self._seed_announcements()
        self.stdout.write(self.style.SUCCESS('Demo data seeded successfully.'))

    def _ensure_superuser(self):
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@sanskaram.edu', 'admin123')
            self.stdout.write('Created superuser: admin / admin123')

    def _seed_faculty(self):
        people_dir = Path(settings.BASE_DIR) / 'static' / 'images' / 'people'
        people_dir.mkdir(parents=True, exist_ok=True)

        def normalize_name(text: str) -> str:
            for prefix in ('Prof.', 'Dr.', 'Mr.', 'Ms.'):
                if text.startswith(prefix):
                    text = text[len(prefix):]
            return ''.join(ch for ch in text.lower() if ch.isalnum())

        # Build lookup from normalized filename stem -> Path
        photo_map = {}
        for img_path in people_dir.iterdir():
            if img_path.is_file() and img_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'}:
                photo_map[normalize_name(img_path.stem)] = img_path

        faculty_list = [
            ('Prof. Ganesh Kumar Dixit', 'Professor, Dean of SOET'),
            ('Prof. Yashpal Yadav', 'Professor'),
            ('Dr. Nishant Jakhar', 'Associate Professor'),
            ('Dr. Prince', 'Assistant Professor'),
            ('Dr. Sarita', 'Assistant Professor'),
            ('Mr. Yatin Chopra', 'Assistant Professor'),
            ('Mr. Rajiv Tiwari', 'Assistant Professor'),
            ('Mr. Ravindra', 'Assistant Professor'),
            ('Ms. Soniya', 'Assistant Professor'),
            ('Ms. Rinku', 'Assistant Professor'),
            ('Mr. Vicky', 'Asst. Professor'),
            ('Mr. Anil', 'Asst. Professor'),
            ('Mr. Sarvesh Kaushik', 'Asst. Professor'),
            ('Ms. Padmini Katare', 'Asst. Professor'),
        ]
        for idx, (name, designation) in enumerate(faculty_list, start=1):
            person, _ = FacultyMember.objects.update_or_create(
                name=name,
                defaults={
                    'designation': designation,
                    'display_order': idx,
                    'is_active': True,
                },
            )
            norm = normalize_name(name)
            matched_path = photo_map.get(norm)
            if not matched_path:
                # Create a sample image named after the person in static/images/people/
                clean_stem = name
                for prefix in ('Prof. ', 'Dr. ', 'Mr. ', 'Ms. '):
                    if clean_stem.startswith(prefix):
                        clean_stem = clean_stem[len(prefix):]
                sample_path = people_dir / f'{clean_stem}.jpeg'
                if not sample_path.exists():
                    img = Image.new('RGB', (480, 600), (20, 48, 86))
                    draw = ImageDraw.Draw(img)
                    draw.rectangle([(14, 14), (465, 585)], outline=(234, 181, 72), width=3)
                    draw.text((40, 270), name, fill=(255, 255, 255))
                    draw.text((40, 305), '(Sample Image - Replace Later)', fill=(234, 181, 72))
                    img.save(sample_path, format='JPEG')
                matched_path = sample_path

            if (not person.photo or self.reupload) and matched_path.exists():
                person.photo.save(
                    f'{norm}{matched_path.suffix.lower()}',
                    ContentFile(matched_path.read_bytes()),
                    save=True,
                )

    def _seed_courses(self):
        demo_courses = [
            {
                'name': 'B.Tech CSE',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Computer Science & Engineering.',
                'about_course': (
                    'B.Tech in Computer Science & Engineering builds strong foundations in '
                    'algorithms, operating systems, databases, computer networks, and software '
                    'engineering across 8 semesters.'
                ),
                'order': 1,
            },
            {
                'name': 'B.Tech AIML',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Artificial Intelligence & Machine Learning.',
                'about_course': (
                    'B.Tech AIML prepares students for intelligent systems engineering, deep '
                    'learning, natural language processing, and applied machine learning.'
                ),
                'order': 2,
            },
            {
                'name': 'B.Tech AIDS',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Artificial Intelligence & Data Science.',
                'about_course': (
                    'B.Tech AIDS focuses on statistical modeling, big data analytics, data '
                    'engineering, and AI-driven decision systems.'
                ),
                'order': 3,
            },
            {
                'name': 'BCA',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Computer Applications (Demo 8-Semester Structure).',
                'about_course': (
                    'BCA equips students with practical programming, web development, database '
                    'management, and cloud application skills.'
                ),
                'order': 4,
            },
            {
                'name': 'M.Tech CSE',
                'degree_level': 'PG',
                'total_semesters': 4,
                'short_description': 'Master of Technology in Computer Science & Engineering.',
                'about_course': (
                    'M.Tech CSE is a 4-semester postgraduate programme emphasizing advanced '
                    'research, distributed systems, and specialized computing.'
                ),
                'order': 5,
            },
            {
                'name': 'B.Tech Mechanical Engineering',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Mechanical Engineering.',
                'about_course': (
                    'B.Tech in Mechanical Engineering covers thermodynamics, fluid mechanics, '
                    'machine design, manufacturing systems, and robotics across 8 semesters.'
                ),
                'order': 6,
            },
            {
                'name': 'B.Tech Electrical Engineering',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Electrical Engineering.',
                'about_course': (
                    'B.Tech in Electrical Engineering focuses on power systems, electrical '
                    'machines, control systems, power electronics, and smart grids.'
                ),
                'order': 7,
            },
            {
                'name': 'B.Tech Civil Engineering',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Civil Engineering.',
                'about_course': (
                    'B.Tech in Civil Engineering provides expertise in structural design, '
                    'geotechnical engineering, transportation, and sustainable infrastructure.'
                ),
                'order': 8,
            },
            {
                'name': 'B.Tech Cyber Security',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Cyber Security.',
                'about_course': (
                    'B.Tech in Cyber Security trains students in network defense, cryptography, '
                    'ethical hacking, digital forensics, and secure software architecture.'
                ),
                'order': 9,
            },
            {
                'name': 'B.Tech CTIS',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Cloud Technology & Information Security.',
                'about_course': (
                    'B.Tech CTIS combines cloud infrastructure, virtualization, DevOps, and '
                    'information security practices across 8 semesters.'
                ),
                'order': 10,
            },
            {
                'name': 'B.Tech IT',
                'degree_level': 'UG',
                'total_semesters': 8,
                'short_description': 'Bachelor of Technology in Information Technology.',
                'about_course': (
                    'B.Tech in Information Technology focuses on enterprise software, web '
                    'technologies, database systems, and network administration.'
                ),
                'order': 11,
            },
            {
                'name': 'MCA',
                'degree_level': 'PG',
                'total_semesters': 4,
                'short_description': 'Master of Computer Applications.',
                'about_course': (
                    'MCA is a 4-semester postgraduate programme focused on advanced software '
                    'development, cloud computing, and enterprise application architecture.'
                ),
                'order': 12,
            },
        ]

        for c_data in demo_courses:
            course, created = Course.objects.get_or_create(
                name=c_data['name'],
                defaults={
                    'degree_level': c_data['degree_level'],
                    'total_semesters': c_data['total_semesters'],
                    'short_description': c_data['short_description'],
                    'about_course': c_data['about_course'],
                    'display_order': c_data['order'],
                },
            )
            if not course.syllabus_pdf or self.reupload:
                pdf_bytes = build_minimal_pdf(f'{course.name} - Official Syllabus')
                course.syllabus_pdf.save(
                    f'{course.slug}_syllabus.pdf',
                    ContentFile(pdf_bytes),
                    save=True,
                )

            for sem_num in range(1, course.total_semesters + 1):
                sem, _ = Semester.objects.get_or_create(
                    course=course,
                    number=sem_num,
                    defaults={'title': f'Semester {sem_num}'},
                )
                for subj_num in range(1, 6):
                    subj_name = f'Subject {subj_num}'
                    subj_code = f'{course.slug.upper()[:4]}-{sem_num}0{subj_num}'
                    subj, _ = Subject.objects.get_or_create(
                        semester=sem,
                        name=subj_name,
                        defaults={
                            'code': subj_code,
                            'display_order': subj_num,
                        },
                    )
                    if not subj.notes_pdf or self.reupload:
                        notes_bytes = build_minimal_pdf(
                            f'{course.name} | {sem.title} | {subj.name} Notes'
                        )
                        subj.notes_pdf.save(
                            f'{course.slug}_s{sem_num}_subj{subj_num}_notes.pdf',
                            ContentFile(notes_bytes),
                            save=True,
                        )

                    for yr in (2025, 2024):
                        for exam_key, exam_label in (
                            ('end_term', 'End-Term'),
                            ('mid_term_1', 'Mid-Term 1'),
                            ('mid_term_2', 'Mid-Term 2'),
                        ):
                            pdf_name = f'{course.slug}_s{sem_num}_subj{subj_num}_{yr}_{exam_key}.pdf'
                            pdf_bytes = build_minimal_pdf(
                                f'{course.name} {sem.title} {subj.name} {yr} {exam_label}'
                            )
                            pyq, pyq_created = PYQ.objects.get_or_create(
                                subject=subj,
                                year=yr,
                                exam_type=exam_key,
                                defaults={
                                    'question_paper_pdf': ContentFile(pdf_bytes, name=pdf_name)
                                },
                            )
                            if not pyq_created and self.reupload:
                                pyq.question_paper_pdf.save(
                                    pdf_name,
                                    ContentFile(pdf_bytes),
                                    save=True,
                                )

    def _seed_events(self):
        demo_events = [
            ('International Conference on Emerging Tech', datetime.date(2026, 3, 18), 'Conference Brochure'),
            ('Star Night 2026', datetime.date(2026, 2, 24), 'Event Schedule'),
            ('Fresher Party 2026', datetime.date(2026, 1, 30), 'Cultural Circular'),
            ('Induction Program 2.0', datetime.date(2025, 9, 12), 'Induction Notice'),
            ('Rang Tarang Holi Celebration', datetime.date(2026, 3, 4), 'Campus Event Ref'),
            ('Annual Hackathon & Tech Fest', datetime.date(2026, 4, 10), 'Rulebook PDF'),
        ]
        for idx, (title, ev_date, ref_label) in enumerate(demo_events, start=1):
            ev, _ = Event.objects.get_or_create(
                title=title,
                defaults={
                    'event_date': ev_date,
                    'description': f'Demo details for {title} at Sanskaram University.',
                    'reference_label': ref_label,
                    'is_featured': True,
                },
            )
            if not ev.image or self.reupload:
                ev.image.save(
                    f'event_{idx}.png',
                    ContentFile(build_placeholder_png(640, 360, (16, 43, 78), title[:32])),
                    save=False,
                )
            if not ev.reference_pdf or self.reupload:
                ev.reference_pdf.save(
                    f'event_{idx}_ref.pdf',
                    ContentFile(build_minimal_pdf(f'Event Reference: {title}')),
                    save=False,
                )
            ev.save()

    def _seed_announcements(self):
        demo_announcements = [
            ('Result declared on 15th June 2026', datetime.date(2026, 6, 14), 'Result Circular'),
            ('Date Sheet Re-appear 1st Semester Examination', datetime.date(2026, 2, 10), 'Exam Date Sheet'),
            ('Admission Open B.Tech 2025-26', datetime.date(2025, 2, 24), 'Admission Brochure'),
            ('Admission Open M.Tech 2025-26', datetime.date(2025, 2, 24), 'PG Admission Notice'),
            ('Admission Open BCA 2025-26', datetime.date(2025, 2, 24), 'BCA Notice'),
            ('UG Program Admissions Open', datetime.date(2024, 7, 19), 'Official Notification'),
        ]
        for idx, (particular, pub_date, ref_label) in enumerate(demo_announcements, start=1):
            ann, _ = Announcement.objects.get_or_create(
                particular=particular,
                defaults={
                    'published_date': pub_date,
                    'reference_label': ref_label,
                    'is_featured': True,
                },
            )
            if not ann.reference_pdf or self.reupload:
                ann.reference_pdf.save(
                    f'announcement_{idx}_ref.pdf',
                    ContentFile(build_minimal_pdf(f'Announcement: {particular}')),
                    save=True,
                )
