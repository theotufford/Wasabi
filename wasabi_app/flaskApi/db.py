import sqlite3
import json
import click
from flask import current_app, g

DATABASE = "wbiDB.db"


def get_db() -> sqlite3.Connection:
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


@click.command('init-db')
def init_db_command():
    click.echo(
        """ \n WARNING: this will clear delete all of the data stored in the database and create new tables. 
       it should only be done if you are just building the application for the first time 
    \n if you are just updating the machine config you can use the \"configUpdate\" command 
    \n """)
    choice = input("do you want to proceed? \n y/n:  ")
    if choice == "y":
        with current_app.open_resource('schema.sql') as f:
            db = get_db()
            db.executescript(f.read().decode('utf8'))
        click.echo('tables cleared and database initialized.')
    else:
        click.echo("aborted")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
