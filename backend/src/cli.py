import click
from flask.cli import with_appcontext
from .services.auth_service import AuthService
from .utils.errors import AppError


@click.command("create-admin")
@click.option("--email", required=True, help="Admin email address")
@click.option("--password", required=True, help="Admin password")
@with_appcontext
def create_admin_command(email: str, password: str):
    """Create a new admin user account."""
    service = AuthService()
    try:
        user = service.create_admin(email=email, password=password)
    except AppError as exc:
        raise click.ClickException(exc.message) from exc
    click.echo(f"Created admin user: {user.email}")
