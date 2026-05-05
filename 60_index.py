#!/usr/bin/env python


####################################################################
####################################################################


#  Import libraries that are commonly part of the
#  Python run time.

import json
import os
from glob import glob
from pathlib import Path

#  Our custom libraries
#
import libraries.l_getConfig as l_getConfig
import libraries.l_getDBHandle as l_getDBHandle
import psycopg2
import psycopg2.errors
from flask import Flask, jsonify, render_template, request, send_from_directory

####################################################################
####################################################################


def f_listSlides(i_slidesDir: str) -> list:

    l_exts = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif")
    l_files = []

    for l_ext in l_exts:
        l_files.extend(glob(os.path.join(i_slidesDir, l_ext)))
        #
    l_files = sorted(set(l_files))

    return [os.path.basename(l_file) for l_file in l_files]

    ##############################


def f_loadConfig(i_baseDir: str) -> dict:

    l_cfg = l_getConfig.f_configFile(i_baseDir, "properties.ini")

    r_return = {}

    r_return["DATABASE_HOST"] = l_cfg.get(
        "database", "DATABASE_HOST", fallback="127.0.0.1"
    ).strip()
    r_return["DATABASE_PORT"] = l_cfg.get(
        "database", "DATABASE_PORT", fallback="5433"
    ).strip()

    r_return["DATABASE_NAME"] = l_cfg.get(
        "database", "DATABASE_NAME", fallback="my_dbnw"
    ).strip()

    r_return["DATABASE_USER"] = l_cfg.get(
        "database", "DATABASE_USER", fallback="yugabyte"
    ).strip()
    r_return["DATABASE_PASSWORD"] = l_cfg.get(
        "database", "DATABASE_PASSWORD", fallback=""
    ).strip()

    r_return["YBAMIN_HOSTS"] = l_cfg.get(
        "database", "YBAMIN_HOSTS", fallback=""
    ).strip()

    return r_return


####################################################################
####################################################################


#  Database handle helper
#


def f_dbGetSrceHandle(i_app):

    return i_app.config["DB_HANDLE_NAME"]


####################################################################
####################################################################


def f_appCreate(i_baseDir: str) -> Flask:

    #  Create the Flask app
    #
    l_app = Flask(__name__)

    #  Set flask defaults for locating files
    #
    l_staticDir = os.path.abspath("44_static")
    l_templateDir = os.path.abspath("45_views")
    #
    l_app.static_folder = l_staticDir
    l_app.template_folder = l_templateDir

    ##############################

    #  Config work
    #
    l_cfg = f_loadConfig(i_baseDir)

    l_app.config["CFG"] = l_cfg
    l_app.config["SLIDES_DIR"] = os.path.join(i_baseDir, "48_slides")

    l_app.config["DB_HANDLE_NAME"] = l_getDBHandle.f_DBHandle(
        l_cfg["DATABASE_HOST"],
        l_cfg["DATABASE_PORT"],
        l_cfg["DATABASE_NAME"],
        l_cfg["DATABASE_USER"],
        l_cfg["DATABASE_PASSWORD"],
        THIS_PROGRAM,
    )
    l_app.config["DB_HANDLE_NAME"].autocommit = True

    ##############################
    ##############################

    #  Beneath this point, our pages
    #
    #  The first few are mostly static
    #

    @l_app.get("/")
    def home():

        return render_template("60_index.html")

    @l_app.get("/slides/<path:filename>")
    def slides_file(filename):

        return send_from_directory(l_app.config["SLIDES_DIR"], filename)

    @l_app.get("/api/slides")
    def api_slides():

        l_files = f_listSlides(l_app.config["SLIDES_DIR"])

        return jsonify({"files": l_files, "count": len(l_files)})

    ##############################

    #  API endpoints for table t1
    #

    @l_app.get("/api/t1/rows")
    def api_t1_rows():

        l_db = f_dbGetSrceHandle(l_app)
        l_cur = l_db.cursor()
        l_cur.execute("SELECT col1, col2, col3, col4 FROM t1 ORDER BY col1")
        l_rows = l_cur.fetchall()
        l_cur.close()

        l_result = []
        #
        for l_row in l_rows:
            l_result.append(
                {
                    "col1": l_row[0],
                    "col2": l_row[1],
                    "col3": l_row[2],
                    "col4": l_row[3],
                }
            )

        return jsonify({"rows": l_result, "count": len(l_result)})

    ##############################

    @l_app.post("/api/t1/add")
    def api_t1_add():

        l_data = request.get_json()
        l_col1 = l_data.get("col1", "").strip()
        l_col2 = l_data.get("col2", "")
        l_col3 = l_data.get("col3", "")
        l_col4 = l_data.get("col4", "")

        if not (l_col1):
            return jsonify({"error": "ERROR: Col1 is required."}), 400

        l_db = f_dbGetSrceHandle(l_app)
        l_db.autocommit = False
        l_cur = l_db.cursor()
        try:
            #  Insert the business data into t1
            #
            l_cur.execute(
                "INSERT INTO t1 (col1, col2, col3, col4) VALUES (%s, %s, %s, %s) "
                "ON CONFLICT (col1) DO UPDATE SET col2 = EXCLUDED.col2, col3 = EXCLUDED.col3, col4 = EXCLUDED.col4",
                (l_col1, l_col2, l_col3, l_col4),
            )

            #  Insert event to outbox (in SAME transaction)
            #
            l_payload = json.dumps(
                {
                    "col1": l_col1,
                    "col2": l_col2,
                    "col3": l_col3,
                    "col4": l_col4,
                }
            )
            l_cur.execute(
                "INSERT INTO my_outbox (aggregate_type, aggregate_id, event_type, payload, created_at) "
                "VALUES (%s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP) "
                "RETURNING id, aggregate_type, aggregate_id, event_type, payload, created_at",
                ("T1", l_col1, "T1RowCreated", l_payload),
            )
            l_outboxRow = l_cur.fetchone()

            l_db.commit()

        except psycopg2.errors.UniqueViolation:
            l_db.rollback()
            l_cur.close()
            l_db.autocommit = True

            return jsonify({"error": "ERROR: Duplicate primary key."}), 409

        except Exception as e:
            l_db.rollback()
            l_cur.close()
            l_db.autocommit = True

            return jsonify({"error": "ERROR: " + str(e)}), 500

        l_cur.close()
        l_db.autocommit = True

        return jsonify(
            {
                "message": "Row added.",
                "outbox": {
                    "id": str(l_outboxRow[0]),
                    "aggregate_type": l_outboxRow[1],
                    "aggregate_id": l_outboxRow[2],
                    "event_type": l_outboxRow[3],
                    "payload": l_outboxRow[4],
                    "created_at": str(l_outboxRow[5]),
                },
            }
        )

    ##############################

    @l_app.post("/api/t1/add2")
    def api_t1_add2():

        l_data = request.get_json()
        l_row1 = l_data.get("row1", {})
        l_row2 = l_data.get("row2", {})

        l_r1_col1 = l_row1.get("col1", "").strip()
        if not l_r1_col1:
            return jsonify({"error": "ERROR: Row 1 Col1 is required."}), 400

        l_r2_col1 = l_row2.get("col1", "").strip()
        if not l_r2_col1:
            return jsonify({"error": "ERROR: Row 2 Col1 is required."}), 400

        l_db = f_dbGetSrceHandle(l_app)
        l_db.autocommit = False
        l_cur = l_db.cursor()
        try:
            #  Insert row 1 into t1
            #
            l_cur.execute(
                "INSERT INTO t1 (col1, col2, col3, col4) VALUES (%s, %s, %s, %s) "
                "ON CONFLICT (col1) DO UPDATE SET col2 = EXCLUDED.col2, col3 = EXCLUDED.col3, col4 = EXCLUDED.col4",
                (
                    l_r1_col1,
                    l_row1.get("col2", ""),
                    l_row1.get("col3", ""),
                    l_row1.get("col4", ""),
                ),
            )

            #  Insert row 1 event to outbox
            #
            l_payload1 = json.dumps(
                {
                    "col1": l_r1_col1,
                    "col2": l_row1.get("col2", ""),
                    "col3": l_row1.get("col3", ""),
                    "col4": l_row1.get("col4", ""),
                }
            )
            l_cur.execute(
                "INSERT INTO my_outbox (aggregate_type, aggregate_id, event_type, payload, created_at) "
                "VALUES (%s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP) "
                "RETURNING id, aggregate_type, aggregate_id, event_type, payload, created_at",
                ("T1", l_r1_col1, "T1RowCreated", l_payload1),
            )
            l_outboxRow1 = l_cur.fetchone()

            #  Insert row 2 into t1
            #
            l_cur.execute(
                "INSERT INTO t1 (col1, col2, col3, col4) VALUES (%s, %s, %s, %s) "
                "ON CONFLICT (col1) DO UPDATE SET col2 = EXCLUDED.col2, col3 = EXCLUDED.col3, col4 = EXCLUDED.col4",
                (
                    l_r2_col1,
                    l_row2.get("col2", ""),
                    l_row2.get("col3", ""),
                    l_row2.get("col4", ""),
                ),
            )

            #  Insert row 2 event to outbox
            #
            l_payload2 = json.dumps(
                {
                    "col1": l_r2_col1,
                    "col2": l_row2.get("col2", ""),
                    "col3": l_row2.get("col3", ""),
                    "col4": l_row2.get("col4", ""),
                }
            )
            l_cur.execute(
                "INSERT INTO my_outbox (aggregate_type, aggregate_id, event_type, payload, created_at) "
                "VALUES (%s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP) "
                "RETURNING id, aggregate_type, aggregate_id, event_type, payload, created_at",
                ("T1", l_r2_col1, "T1RowCreated", l_payload2),
            )
            l_outboxRow2 = l_cur.fetchone()

            l_db.commit()

        except Exception as e:
            l_db.rollback()
            l_cur.close()
            l_db.autocommit = True
            return jsonify({"error": "ERROR: " + str(e)}), 500

        l_cur.close()
        l_db.autocommit = True

        return jsonify(
            {
                "message": "2 rows added.",
                "outbox": [
                    {
                        "id": str(l_outboxRow1[0]),
                        "aggregate_type": l_outboxRow1[1],
                        "aggregate_id": l_outboxRow1[2],
                        "event_type": l_outboxRow1[3],
                        "payload": l_outboxRow1[4],
                        "created_at": str(l_outboxRow1[5]),
                    },
                    {
                        "id": str(l_outboxRow2[0]),
                        "aggregate_type": l_outboxRow2[1],
                        "aggregate_id": l_outboxRow2[2],
                        "event_type": l_outboxRow2[3],
                        "payload": l_outboxRow2[4],
                        "created_at": str(l_outboxRow2[5]),
                    },
                ],
            }
        )

    ##############################

    @l_app.delete("/api/t1/deleteall")
    def api_t1_deleteall():

        l_db = f_dbGetSrceHandle(l_app)
        l_db.autocommit = False
        l_cur = l_db.cursor()

        try:
            #  Delete all rows from t1
            #
            l_cur.execute("DELETE FROM t1")
            l_count = l_cur.rowcount

            #  Insert event to outbox (in SAME transaction)
            #
            l_payload = json.dumps({"rows_deleted": l_count})
            l_cur.execute(
                "INSERT INTO my_outbox (aggregate_type, aggregate_id, event_type, payload, created_at) "
                "VALUES (%s, %s, %s, %s::jsonb, CURRENT_TIMESTAMP) "
                "RETURNING id, aggregate_type, aggregate_id, event_type, payload, created_at",
                ("T1", "ALL", "T1AllRowsDeleted", l_payload),
            )
            l_outboxRow = l_cur.fetchone()

            l_db.commit()

        except Exception as e:
            l_db.rollback()
            l_cur.close()
            l_db.autocommit = True

            return jsonify({"error": "ERROR: " + str(e)}), 500

        l_cur.close()
        l_db.autocommit = True

        return jsonify(
            {
                "message": f"{l_count} Rows deleted.",
                "count": l_count,
                "outbox": {
                    "id": str(l_outboxRow[0]),
                    "aggregate_type": l_outboxRow[1],
                    "aggregate_id": l_outboxRow[2],
                    "event_type": l_outboxRow[3],
                    "payload": l_outboxRow[4],
                    "created_at": str(l_outboxRow[5]),
                },
            }
        )

    ##############################

    return l_app


####################################################################
####################################################################


THIS_PROGRAM = "60_index - yugabyteDB title for this demo"

#  Our program main
#
if __name__ == "__main__":
    BASE_DIR = str(Path(__file__).resolve().parent)
    #
    l_app = f_appCreate(BASE_DIR)
    l_app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5019")), debug=True)
