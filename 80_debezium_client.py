#!/usr/bin/env python


#  Read Debezium, output message to screen.
#
#  You can start this program before starting Debezium, or not.
#  And, you can restart this program without affecting Debezium.
#


####################################################################
####################################################################


import json
import os
from datetime import datetime

from flask import Flask, jsonify, render_template, request

####################################################################
####################################################################


my_app = Flask(__name__)

my_app.static_folder = os.path.abspath("44_static")
my_app.template_folder = os.path.abspath("45_views")

TRACE_FILE = "82_debezium_client.trace.txt"

event_log = []


####################################################################
####################################################################


def format_event(data):

    try:
        payload = data.get("payload", {})
        after = payload.get("after")

        if not after:
            return "  (no 'after' data in event)"

        event_type = after.get("event_type", {}).get("value", "")
        event_payload_raw = after.get("payload", {}).get("value", "{}")
        event_payload = json.loads(event_payload_raw)

        lines = [f"  Event Type : {event_type}"]

        if event_type == "T1RowCreated":
            col1 = event_payload.get("col1", "")
            col2 = event_payload.get("col2", "")
            col3 = event_payload.get("col3", "")
            col4 = event_payload.get("col4", "")
            lines.append(f"  SQL        : INSERT INTO t1 (col1, col2, col3, col4)")
            lines.append(
                f"               VALUES ('{col1}', '{col2}', '{col3}', '{col4}');"
            )

        elif event_type == "T1AllRowsDeleted":
            count = event_payload.get("rows_deleted", "?")
            lines.append(f"  SQL        : DELETE FROM t1;")
            lines.append(f"  Rows       : {count}")

        else:
            lines.append(f"  Payload    : {event_payload_raw}")

        # -- Transaction metadata from Debezium envelope
        txn = payload.get("transaction")
        if txn:
            txn_id = txn.get("id", "")
            total_order = txn.get("total_order", "")
            dc_order = txn.get("data_collection_order", "")
            lines.append(
                f"  Transaction: id={txn_id}  total_order={total_order}  data_collection_order={dc_order}"
            )
        else:
            lines.append(f"  Transaction: (none)")

        return chr(10).join(lines)

    except Exception as e:
        return f"  (parse error: {e})"


####################################################################
####################################################################


@my_app.route("/")
def home():

    return render_template("70_index.html")


@my_app.route("/events", methods=["POST"])
def receive_event():

    l_data = request.get_json(silent=True) or request.get_data(as_text=True)

    timestamp = datetime.now().isoformat()
    readable = format_event(l_data) if isinstance(l_data, dict) else ""

    entry = f"[{timestamp}]" + chr(10) + readable

    event_log.insert(0, entry)

    with open(TRACE_FILE, "a") as f:
        f.write(entry + chr(10) + chr(10))

    print(chr(10) + entry)

    return "OK", 200


@my_app.route("/api/events")
def api_events():

    return jsonify({"text": chr(10).join(event_log)})


####################################################################
####################################################################


if __name__ == "__main__":
    my_app.run(host="0.0.0.0", port=5020)
