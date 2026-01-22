from flask import render_template, redirect, url_for, request, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user

from app.models import db, User, Job, Application


def register_routes(app):

    # -------------------- Register --------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name")
            email = request.form.get("email")
            password = request.form.get("password")
            role = request.form.get("role")

            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                flash("Email already registered!", "danger")
                return redirect(url_for("register"))

            hashed_password = generate_password_hash(password)

            new_user = User(
                name=name,
                email=email,
                password=hashed_password,
                role=role
            )

            db.session.add(new_user)
            db.session.commit()

            flash("Registration Successful ✅ Now Login!", "success")
            return redirect(url_for("login"))

        return render_template("register.html")


    # -------------------- Login --------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email")
            password = request.form.get("password")

            user = User.query.filter_by(email=email).first()

            if user and check_password_hash(user.password, password):
                login_user(user)
                flash("Login Successful ✅", "success")
                return redirect(url_for("dashboard"))

            flash("Invalid Email or Password ❌", "danger")
            return redirect(url_for("login"))

        return render_template("login.html")


    # -------------------- Dashboard (Separate UI) --------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        if current_user.role == "recruiter":
            return render_template("recruiter_dashboard.html", user=current_user)
        return render_template("jobseeker_dashboard.html", user=current_user)


    # -------------------- Logout --------------------
    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("Logged out successfully ✅", "success")
        return redirect(url_for("home"))


    # -------------------- Post Job (Recruiter only) --------------------
    @app.route("/post-job", methods=["GET", "POST"])
    @login_required
    def post_job():
        if current_user.role != "recruiter":
            flash("Only recruiters can post jobs ❌", "danger")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            title = request.form.get("title")
            company = request.form.get("company")
            location = request.form.get("location")
            salary = request.form.get("salary")
            description = request.form.get("description")

            new_job = Job(
                title=title,
                company=company,
                location=location,
                salary=salary,
                description=description,
                recruiter_id=current_user.id
            )

            db.session.add(new_job)
            db.session.commit()

            flash("Job Posted Successfully ✅", "success")
            return redirect(url_for("jobs"))

        return render_template("post_job.html")


    # -------------------- Jobs Listing --------------------
    @app.route("/jobs")
    def jobs():
        all_jobs = Job.query.order_by(Job.id.desc()).all()
        return render_template("jobs.html", jobs=all_jobs)


    # -------------------- Job Detail --------------------
    @app.route("/job/<int:job_id>")
    def job_detail(job_id):
        job = Job.query.get_or_404(job_id)
        return render_template("job_detail.html", job=job)


    # -------------------- Apply Job (Jobseeker only) --------------------
    @app.route("/apply/<int:job_id>", methods=["POST"])
    @login_required
    def apply_job(job_id):
        if current_user.role != "jobseeker":
            flash("Only job seekers can apply ❌", "danger")
            return redirect(url_for("jobs"))

        existing = Application.query.filter_by(
            job_id=job_id,
            user_id=current_user.id
        ).first()

        if existing:
            flash("You already applied for this job ✅", "warning")
            return redirect(url_for("job_detail", job_id=job_id))

        new_app = Application(job_id=job_id, user_id=current_user.id)
        db.session.add(new_app)
        db.session.commit()

        flash("Applied Successfully ✅", "success")
        return redirect(url_for("dashboard"))


    # -------------------- Jobseeker: My Applications --------------------
    @app.route("/my-applications")
    @login_required
    def my_applications():
        if current_user.role != "jobseeker":
            flash("Only job seekers can view applications ❌", "danger")
            return redirect(url_for("dashboard"))

        apps = Application.query.filter_by(
            user_id=current_user.id
        ).order_by(Application.id.desc()).all()

        return render_template("my_applications.html", apps=apps)


    # -------------------- Recruiter: View Applicants --------------------
    @app.route("/applicants")
    @login_required
    def applicants():
        if current_user.role != "recruiter":
            flash("Only recruiters can view applicants ❌", "danger")
            return redirect(url_for("dashboard"))

        apps = (
            Application.query.join(Job)
            .filter(Job.recruiter_id == current_user.id)
            .order_by(Application.id.desc())
            .all()
        )

        return render_template("applicants.html", apps=apps)


    # -------------------- Recruiter: Update Application Status --------------------
    @app.route("/update-status/<int:app_id>/<string:new_status>")
    @login_required
    def update_status(app_id, new_status):
        if current_user.role != "recruiter":
            flash("Only recruiters can update status ❌", "danger")
            return redirect(url_for("dashboard"))

        app_obj = Application.query.get_or_404(app_id)

        # Recruiter can only update applications of their own jobs
        job = Job.query.get(app_obj.job_id)
        if job.recruiter_id != current_user.id:
            flash("Not allowed ❌", "danger")
            return redirect(url_for("dashboard"))

        if new_status not in ["accepted", "rejected", "pending"]:
            flash("Invalid status ❌", "danger")
            return redirect(url_for("applicants"))

        app_obj.status = new_status
        db.session.commit()

        flash("Application status updated ✅", "success")
        return redirect(url_for("applicants"))
