"""Students blueprint: list (search/filter/pagination), create, detail, edit, delete, enrollment."""
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import login_required
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.blueprints.courses.forms import EnrollForm, GradeForm
from app.blueprints.students.forms import StudentForm
from app.extensions import db
from app.services import course_service, student_service
from app.services.student_service import GENDERS, STATUSES

students_bp = Blueprint("students", __name__)


# ── List: search + filter + pagination ──────────────────────────
@students_bp.route("/", methods=["GET"])
@login_required
def list_students():
    search = request.args.get("q", "", type=str).strip()
    gender = request.args.get("gender", "", type=str)
    status = request.args.get("status", "", type=str)
    page = request.args.get("page", 1, type=int)

    pagination = student_service.list_students(
        search=search or None,
        gender=gender or None,
        status=status or None,
        page=page,
        per_page=10,
    )

    return render_template(
        "students/list.html",
        pagination=pagination,
        students=pagination.items,
        search=search,
        gender=gender,
        status=status,
        genders=GENDERS,
        statuses=STATUSES,
    )


# ── Create ──────────────────────────────────────────────────────
@students_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_student():
    form = StudentForm()

    # On GET, prefill a proposed registration number so the user can edit it
    if request.method == "GET" and not form.registration_number.data:
        form.registration_number.data = (
            student_service.generate_registration_number()
        )

    if form.validate_on_submit():
        try:
            student = student_service.create_student(
                {
                    "registration_number": form.registration_number.data,
                    "first_name": form.first_name.data,
                    "last_name": form.last_name.data,
                    "gender": form.gender.data,
                    "date_of_birth": form.date_of_birth.data,
                    "email": form.email.data,
                    "phone": form.phone.data,
                    "address": form.address.data,
                    "city": form.city.data,
                    "country": form.country.data,
                    "registration_date": form.registration_date.data,
                    "status": form.status.data,
                }
            )
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except IntegrityError:
            db.session.rollback()
            flash(
                "Could not create student: registration number or email conflicts "
                "with an existing record.",
                "danger",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "Database error while creating the student. Please try again.",
                "danger",
            )
        else:
            flash(
                f"Student '{student.full_name}' was created successfully.",
                "success",
            )
            return redirect(
                url_for("students.detail_student", student_id=student.id)
            )

    return render_template(
        "students/form.html", form=form, mode="create", student=None
    )


# ── Detail ──────────────────────────────────────────────────────
@students_bp.route("/<int:student_id>", methods=["GET"])
@login_required
def detail_student(student_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)
    available = course_service.available_courses_for(student)
    enroll_form = EnrollForm(courses=available)
    grade_form = GradeForm()
    return render_template(
        "students/detail.html",
        student=student,
        enroll_form=enroll_form,
        grade_form=grade_form,
        available_courses=available,
    )


# ── Edit ────────────────────────────────────────────────────────
@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)

    form = StudentForm(obj=student, student=student)

    if form.validate_on_submit():
        try:
            student_service.update_student(
                student,
                {
                    "registration_number": form.registration_number.data,
                    "first_name": form.first_name.data,
                    "last_name": form.last_name.data,
                    "gender": form.gender.data,
                    "date_of_birth": form.date_of_birth.data,
                    "email": form.email.data,
                    "phone": form.phone.data,
                    "address": form.address.data,
                    "city": form.city.data,
                    "country": form.country.data,
                    "registration_date": form.registration_date.data,
                    "status": form.status.data,
                },
            )
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except IntegrityError:
            db.session.rollback()
            flash(
                "Could not update student: registration number or email conflicts "
                "with another record.",
                "danger",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "Database error while updating the student. Please try again.",
                "danger",
            )
        else:
            flash("Student updated successfully.", "success")
            return redirect(
                url_for("students.detail_student", student_id=student.id)
            )

    return render_template(
        "students/form.html", form=form, mode="edit", student=student
    )


# ── Delete ──────────────────────────────────────────────────────
@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)

    name = student.full_name
    student_service.delete_student(student)
    flash(f"Student '{name}' was deleted.", "success")
    return redirect(url_for("students.list_students"))


# ── Enrollment actions (from student detail page) ───────────────
@students_bp.route("/<int:student_id>/enroll", methods=["POST"])
@login_required
def enroll_student(student_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)

    courses = course_service.available_courses_for(student)
    form = EnrollForm(courses=courses)

    if not courses:
        flash("There are no available courses to enroll in.", "warning")
        return redirect(url_for("students.detail_student", student_id=student.id))

    if form.validate_on_submit():
        course = course_service.get_course_or_none(form.course_id.data)
        if course is None:
            flash("Selected course does not exist.", "danger")
            return redirect(
                url_for("students.detail_student", student_id=student.id)
            )
        try:
            course_service.enroll_student(student, course)
        except ValueError as exc:
            flash(str(exc), "warning")
        else:
            flash(f"Enrolled in {course.course_code}.", "success")
    else:
        flash("Please choose a valid course.", "danger")

    return redirect(url_for("students.detail_student", student_id=student.id))


@students_bp.route(
    "/<int:student_id>/enrollments/<int:enrollment_id>/unenroll",
    methods=["POST"],
)
@login_required
def unenroll_student(student_id: int, enrollment_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)

    enrollment = course_service.get_enrollment_or_none(enrollment_id)
    if enrollment is None or enrollment.student_id != student.id:
        abort(404)

    code = enrollment.course.course_code
    course_service.unenroll(enrollment)
    flash(f"Unenrolled from {code}.", "success")
    return redirect(url_for("students.detail_student", student_id=student.id))


@students_bp.route(
    "/<int:student_id>/enrollments/<int:enrollment_id>/grade",
    methods=["POST"],
)
@login_required
def set_grade(student_id: int, enrollment_id: int):
    student = student_service.get_student_or_none(student_id)
    if student is None:
        abort(404)

    enrollment = course_service.get_enrollment_or_none(enrollment_id)
    if enrollment is None or enrollment.student_id != student.id:
        abort(404)

    form = GradeForm()
    if form.validate_on_submit():
        try:
            course_service.set_grade(enrollment, form.grade.data)
        except ValueError as exc:
            flash(str(exc), "danger")
        else:
            flash("Grade updated.", "success")
    return redirect(url_for("students.detail_student", student_id=student.id))
