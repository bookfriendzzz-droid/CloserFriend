from flask import g
from Models import db
from sqlalchemy import text

class SQLiteCompat:
    def __init__(self):
        self.session = db.session

    def execute(self, sql, params=()):
        self._result = self.session.execute(text(sql), params)
        return self

    def fetchone(self):
        return self._result.fetchone()

    def fetchall(self):
        return self._result.fetchall()

    def commit(self):
        self.session.commit()

    def close(self):
        pass


def get_db():
    if 'db' not in g:
        g.db = SQLiteCompat()
    return g.db


def close_db(error=None):
    db_obj = g.pop("db", None)
    if db_obj is not None:
        db_obj.session.close()


def init_db(app):
    # register teardown function properly
    app.teardown_appcontext(close_db)

    # create tables
    with app.app_context():
        db.create_all()