![YugabyteDB CDC Outbox Pattern](images/banner.png)

# YugabyteDB CDC Demo -- Outbox Pattern with gRPC and Debezium

This project demonstrates Change Data Capture (CDC) on YugabyteDB using the **gRPC CDC path** with the **Transactional Outbox Pattern**. Changes written to an outbox table are captured by Debezium Server via YugabyteDB's native gRPC CDC connector and delivered as HTTP POST events to a Python consumer.

## Architecture

```
Flask Web App (port 5019)
    |
    |  INSERT into t1 + my_outbox
    v
YugabyteDB (YSQL)
    |
    |  gRPC CDC stream (per-tablet, parallel)
    v
Debezium Server (Java, gRPC connector)
    |
    |  HTTP POST /events
    v
Debezium Client (port 5020) -- receives and displays CDC events
```

## What It Does

- **Source App** (`60_index.py`, port 5019): A Flask web application with a tabbed UI. Add rows to table `t1`; each insert also writes a corresponding event to the `my_outbox` table within the same transaction. Supports adding one or two rows per transaction to demonstrate transaction metadata grouping.
- **Outbox Table** (`my_outbox`): Stores structured CDC events with aggregate type, aggregate ID, event type, and a JSON payload.
- **Debezium Server**: Connects to YugabyteDB via the gRPC CDC connector, reads the change stream for `my_outbox`, and delivers each change as an HTTP POST to the consumer.
- **Consumer** (`80_debezium_client.py`, port 5020): A Flask app that receives Debezium HTTP POST events, parses the envelope (including transaction metadata: id, total_order, data_collection_order), and displays them in a web UI.

## Prerequisites

- YugabyteDB cluster (2024.2+ recommended)
- Python 3.8+ with `flask` and `psycopg2`
- Debezium Server 2.5+ with the YugabyteDB gRPC connector
- Java 11+ (for Debezium Server)

## Setup

1. **Edit `properties.ini`** -- Set your database host, port, database name, user, and master addresses.

2. **Create the database and tables**:
   ```bash
   cd "20 - SQL"
   bash 60_runAllSQL.sh
   ```
   This creates table `t1`, the `my_outbox` table, and a CDC change stream via `yb-admin`.

3. **Configure Debezium Server** -- Copy `95 - debezium_application.properties` to your Debezium Server's `conf/application.properties`. The reset script (`60_runAllSQL.sh`) will template in the correct database connection values and stream ID.

4. **Start Debezium Server**:
   ```bash
   bash "90 - Start Debezium server in foreground.sh"
   ```

5. **Start the consumer**:
   ```bash
   python3 80_debezium_client.py
   ```
   Open http://localhost:5020 to see incoming CDC events.

6. **Start the source app**:
   ```bash
   python3 60_index.py
   ```
   Open http://localhost:5019, go to the "Table - T1" tab, and add rows.

## File Structure

| File | Description |
|------|-------------|
| `60_index.py` | Flask source app (port 5019) with slide viewer and data entry UI |
| `80_debezium_client.py` | Flask consumer (port 5020) that receives Debezium HTTP POST events |
| `95 - debezium_application.properties` | Debezium Server configuration template |
| `90 - Start Debezium server in foreground.sh` | Script to launch Debezium Server |
| `properties.ini` | Database connection and cluster configuration |
| `20 - SQL/10 - Create DDL.sql` | DDL for tables `t1` and `my_outbox` |
| `20 - SQL/60_runAllSQL.sh` | Full reset script: drops/creates tables, manages CDC streams |
| `44_static/` | CSS and JavaScript for the web UI |
| `45_views/` | HTML templates |
| `48_slides/` | Slide images displayed in the Overview tab |
| `libraries/` | Shared Python modules for config and DB connection handling |

## How the Outbox Pattern Works

1. The application writes a business row (`t1`) and an outbox event (`my_outbox`) in a single database transaction.
2. Debezium monitors the `my_outbox` table via YugabyteDB's gRPC CDC stream.
3. Each new outbox row is delivered as a structured JSON event to the consumer.
4. The consumer displays the event metadata including transaction grouping information.

This pattern ensures that CDC events are only emitted for changes that actually committed, and provides a clean contract between the producing application and downstream consumers.
