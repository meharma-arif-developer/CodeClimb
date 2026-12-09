"""Custom Flask CLI commands. Admins are created ONLY here, never via the website."""
import re
import click
from app.extensions import db
from app.models import User
from app.models.user import ROLE_ADMIN


def register_cli(app):
    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username, email, password):
        """Create an administrator account."""
        email = email.strip().lower()
        if len(password) < 8 or not re.search(r"\d", password) or not re.search(r"[A-Za-z]", password):
            raise click.ClickException("Password needs 8+ characters with letters and numbers.")
        if User.query.filter((User.email == email) | (User.username == username)).first():
            raise click.ClickException("Username or email already exists.")
        user = User(username=username, email=email, role=ROLE_ADMIN)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Admin '{username}' created.")

    @app.cli.command("seed-content")
    def seed_content():
        """Load the C++ course (safe to run repeatedly)."""
        from app.services.seed_service import seed_cpp_course, seed_challenges, seed_achievements, seed_more_courses
        click.echo("C++ course loaded." if seed_cpp_course() else "C++ course already exists.")
        click.echo(f"{seed_challenges()} new challenges loaded.")
        click.echo(f"{seed_achievements()} new achievements loaded.")
        click.echo(f"{seed_more_courses()} new courses loaded.")
