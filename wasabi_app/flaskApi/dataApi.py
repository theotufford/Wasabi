from flask import Flask, jsonify, Blueprint, request, session
from .db import get_db, close_db
import threading
import time
import json


def getExperiment(data):
    db = get_db()
    if data.get('version') is not None:
        resp = db.execute(
            """
                          SELECT * FROM experiments
                          WHERE ID = ?
                          AND version = ?
                          """, (data['id'], data['version'],)).fetchone()
    else:  # if no version is given the highest versioned instance is returned
        resp = db.execute(
            """
                SELECT *
                FROM experiments
                WHERE ID = ?
                ORDER BY version DESC
                LIMIT 1;
                """, (data['id'],)).fetchone()

    close_db()
    return resp


bp = Blueprint('dataApi', __name__, url_prefix='/dataApi')


@bp.route('/deleteExperiment', methods=["POST"])
def deleteExperiment():
    data = request.get_json()
    db = get_db()
    db.execute("""
               DELETE FROM experiments
               WHERE ID = ?
               AND version = ?
               """, (
        data['id'],
        data['version']))
    db.commit()
    close_db()
    return jsonify({"data": f"deleted {data['id']} v{data['version']} "})


@bp.route('/fetchExperiment', methods=["POST"])
def fetchExperiment():
    data = request.get_json()
    print(data)
    dbRepsonse = getExperiment(data)
    if dbRepsonse is None:
        return jsonify({"failure": True})
    exp = json.loads(dict(dbRepsonse)["data"])
    print(f"exp: {exp}")
    return jsonify(exp)


@bp.route('/saveExperiment', methods=["POST"])
def saveExperiment():
    data = request.get_json()
    print(f"saving {data}")
    db = get_db()
    autoSave = data["autosave"]
    id = data["id"]
    version = int(data["version"])

    experimentJson = json.dumps(data)
    dbFetch = getExperiment({"id": id})
    selected = {}

    if dbFetch is not None:
        selected = dict(dbFetch)
    if selected.get('data') == experimentJson:  # duplicate protection
        print('trying to save duplicate, aborting')
        return jsonify('trying to save a perfect duplicate')

    if not autoSave:

        if version != 0:
            version += 1

        db.execute("""
                   INSERT INTO experiments
                   (data, ID, version)
                   VALUES (?, ?, ?)
                   """,
                   (experimentJson, id, version))
        db.commit()
        close_db()
        return jsonify({"version": version})

    db.execute("""
               UPDATE experiments
               SET data = ?
               WHERE (id = ?) AND (version = ?)
               """, (experimentJson, id, version))
    db.commit()
    close_db()

    return jsonify({"status": 1})


@bp.route('/search_experiments', methods=["POST"])
def search_experiments():
    db = get_db()
    data = request.get_json()
    search = data["search_value"]
    db_row_outputs = []
    pattern = f"{search}*"
    search_resp = db.execute("""
               SELECT DISTINCT ID
               FROM experiments_fts
               WHERE data match ?
               ORDER BY version DESC
               """, (pattern,)).fetchall()
    highest_ids = [row[0] for row in search_resp]
    placeholders = ",".join("?" for _ in highest_ids)
    print(f"{placeholders=}")
    query = f"""
    SELECT *
    FROM experiments
    WHERE id IN ({placeholders})
    LIMIT 15
    """
    db_row_outputs = [dict(row)
                      for row in db.execute(query, (highest_ids)).fetchall()]

    close_db()
    return jsonify({"data": db_row_outputs})


@bp.route('/add_solution', methods=["POST"])
def add_solution():
    db = get_db()
    data = request.get_json()
    ID = data["id"]
    print(f"adding solution: {data}")
    db.execute("""
               INSERT INTO solutions (ID, metadata)
               VALUES (?, ?)
               WHERE NOT EXISTS (
                   SELECT 1
                   FROM solutions
                   WHERE ID = (?))
               """,
               (ID, json.dumps(data), ID))
    db.commit()
    close_db()
    return jsonify('success')


@bp.route('/modify_solution', methods=["POST"])
def modify_solution():
    data = request.get_json()
    print(f"modifying solution: {data}")
    ID = data["id"]
    db = get_db()
    db.execute("""
               UPDATE solutions
               SET metadata = ?
               WHERE (ID = ?)
               """, (json.dumps(data), ID))
    db.commit()
    close_db()
    return jsonify('success')


@bp.route('/delete_solution', methods=["POST"])
def delete_solution():
    data = request.get_json()
    db = get_db()
    db.execute("""
               DELETE FROM solutions
               WHERE ID = ?
               """, (
        data["ID"],))
    db.commit()
    close_db()
    return jsonify({"data": f"deleted {data['ID']}"})


@bp.route('/get_solution', methods=["POST"])
def get_solution():
    data = request.get_json()
    ID = data["ID"]
    db = get_db()
    value = db.execute("""
                      SELECT metadata
                      FROM solutions
                      WHERE ID = ?
                      """, (ID,)).fetchone()
    if value is None:
        return jsonify({"failure": True})
    close_db()
    return jsonify({"data": json.loads(dict(value)["metadata"])})


@bp.route('/search_solutions', methods=["POST"])
def search_solutions():
    db = get_db()
    data = request.get_json()
    search = data["search_value"]
    pattern = f"{search}*"
    if pattern == "*":
        return jsonify({"data": []})
    search_resp = db.execute("""
               SELECT *
               FROM solutions_fts
               WHERE metadata match ?
               """, (pattern,)).fetchall()
    close_db()
    db_value = [dict(row) for row in search_resp]
    print(f"db response to solution search '{pattern}': {db_value}")
    return jsonify({"data": db_value})


@bp.route('/dump_solutions', methods=["POST"])
def dump_solutions():
    db = get_db()
    dump = db.execute("""
                       SELECT * FROM solutions
                       """).fetchall()
    dump_dict = {k: v for k, v in dict(dump).items() if k is not None}
    print(dump_dict)
    return jsonify({"data": dump_dict})


@bp.route('/get_authors', methods=["POST"])
def get_authors():
    db = get_db()
    authors = []
    dump = db.execute("""
                      SELECT name
                      FROM authors
                      """).fetchall()
    close_db()
    for row in dump:
        rowdict = dict(row)
        authors.append(rowdict["name"])
    print(f"returning authors: {authors}")
    close_db()
    return jsonify({"data": authors})


@bp.route('/new_author', methods=["POST"])
def new_author():
    db = get_db()
    data = request.get_json()
    print(f"making new author: {data}")
    db.execute("""
               INSERT INTO authors (name)
               VALUES (?)
               """,
               (data["name"],))
    db.commit()
    close_db()
    return jsonify('success')
