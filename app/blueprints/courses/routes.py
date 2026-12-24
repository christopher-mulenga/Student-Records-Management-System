"""Courses blueprint: list (search/filter/pagination), create, detail, edit, delete."""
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

from app.blueprints.courses.forms import CourseForm
from app.extensions import db
from app.services import course_service

courses_bp = Blueprint("courses", __name__)


@courses_bp.route("/", methods=["GET"])
@login_required
def list_courses():
    search = request.args.get("q", "", type=str).strip()
    department = request.args.get("department", "", type=str)
    page = request.args.get("page", 1, type=int)

    pagination = course_service.list_courses(
        search=search or None,
        department=department or None,
        page=page,
        per_page=10,
    )

    return render_template(
        "courses/list.html",
        pagination=pagination,
        courses=pagination.items,
        search=search,
        department=department,
        departments=course_service.departments(),
    )


@courses_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_course():
    form = CourseForm()
    if form.validate_on_submit():
        try:
            course = course_service.create_course(
                {
                    "course_code": form.course_code.data,
                    "course_name": form.course_name.data,
                    "description": form.description.data,
                    "credits": form.credits.data,
                    "department": form.department.data,
                }
            )
        except IntegrityError:
            db.session.rollback()
            flash(
                "Could not create course: the course code is already in use.",
                "danger",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "Database error while creating the course. Please try again.",
                "danger",
            )
        else:
            flash(f"Course '{course.course_code}' was created.", "success")
            return redirect(
                url_for("courses.detail_course", course_id=course.id)
            )
    return render_template(
        "courses/form.html", form=form, mode="create", course=None
    )


@courses_bp.route("/<int:course_id>", methods=["GET"])
@login_required
def detail_course(course_id: int):
    course = course_service.get_course_or_none(course_id)
    if course is None:
        abort(404)
    return render_template("courses/detail.html", course=course)


@courses_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
def edit_course(course_id: int):
    course = course_service.get_course_or_none(course_id)
    if course is None:
        abort(404)

    form = CourseForm(obj=course, course=course)
    if form.validate_on_submit():
        try:
            course_service.update_course(
                course,
                {
                    "course_code": form.course_code.data,
                    "course_name": form.course_name.data,
                    "description": form.description.data,
                    "credits": form.credits.data,
                    "department": form.department.data,
                },
            )
        except IntegrityError:
            db.session.rollback()
            flash(
                "Could not update course: the course code is already in use.",
                "danger",
            )
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "Database error while updating the course. Please try again.",
                "danger",
            )
        else:
            flash("Course updated successfully.", "success")
            return redirect(
                url_for("courses.detail_course", course_id=course.id)
            )
    return render_template(
        "courses/form.html", form=form, mode="edit", course=course
    )


@courses_bp.route("/<int:course_id>/delete", methods=["POST"])
@login_required
def delete_course(course_id: int):
    course = course_service.get_course_or_none(course_id)
    if course is None:
        abort(404)

    code = course.course_code
    course_service.delete_course(course)
    flash(
        f"Course '{code}' was deleted along with its enrollments.", "success"
    )
    return redirect(url_for("courses.list_courses"))
