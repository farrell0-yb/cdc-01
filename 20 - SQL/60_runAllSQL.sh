#!/bin/bash


#  60_runAllSQL.sh
#
#  Full demo reset.
#
#     0. Creates the database if it doesn't exist.
#     1. Runs the DDL (drops and recreates tables).
#     2. Deletes any existing CDC change data streams.
#     3. Creates a fresh CDC change data stream.
#     4. Truncates the Debezium client trace file.
#
#  Usage:  bash 60_runAllSQL.sh
#          (run from the "20 - SQL" directory, or from the project root)
#

set -e


###################################################
#  Load properties
###################################################

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PROPERTIES_FILE="$PROJECT_ROOT/properties.ini"

if [ ! -f "$PROPERTIES_FILE" ]; then
   echo "ERROR: Cannot find properties.ini at $PROPERTIES_FILE"
   exit 1
fi

source "$PROPERTIES_FILE"

DATABASE_HOST=$(grep -E '^DATABASE_HOST=' "$PROPERTIES_FILE" | cut -d'=' -f2 | tr -d '[:space:]')
DATABASE_PORT=$(grep -E '^DATABASE_PORT=' "$PROPERTIES_FILE" | cut -d'=' -f2 | tr -d '[:space:]')
DATABASE_NAME=$(grep -E '^DATABASE_NAME=' "$PROPERTIES_FILE" | cut -d'=' -f2 | tr -d '[:space:]')
DATABASE_USER=$(grep -E '^DATABASE_USER=' "$PROPERTIES_FILE" | cut -d'=' -f2 | tr -d '[:space:]')


#  Find yb-admin
#
YB_ADMIN=""
for path in "${YB_ADMIN_PATHS[@]}"
   do
   if [ -f "$path" ]; then
      YB_ADMIN="$path"
      break
   fi
   done

if [ -z "$YB_ADMIN" ]; then
   echo "ERROR: yb-admin not found in any configured path."
   exit 1
fi


echo ""
echo ""
echo "=============================================="
echo "  Demo Reset"
echo "  Target: $DATABASE_USER@$DATABASE_HOST:$DATABASE_PORT/$DATABASE_NAME"
echo "=============================================="
echo ""


###################################################
#  Step 0 -- Create the database if it doesn't exist
###################################################

echo "Creating database $DATABASE_NAME (if it doesn't exist) .."

ysqlsh \
   -h "$DATABASE_HOST" \
   -p "$DATABASE_PORT" \
   -d "yugabyte" \
   -U "$DATABASE_USER" \
   -c "SELECT 'CREATE DATABASE $DATABASE_NAME' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DATABASE_NAME')\gexec" \
   2>/dev/null || true

echo ""


###################################################
#  Step 1 -- Run the DDL
###################################################

cd "$SCRIPT_DIR"

SQL_FILES=(
   "10 - Create DDL.sql"
   )

for SQL_FILE in "${SQL_FILES[@]}"
   do

   if [ ! -f "$SQL_FILE" ]; then
      echo "WARNING: $SQL_FILE not found, skipping .."
      continue
   fi

   echo "Running: $SQL_FILE .."

   ysqlsh \
      -h "$DATABASE_HOST" \
      -p "$DATABASE_PORT" \
      -d "$DATABASE_NAME" \
      -U "$DATABASE_USER" \
      -f "$SQL_FILE" \
      -v ON_ERROR_STOP=1

   echo "Done: $SQL_FILE"
   echo ""

   done


###################################################
#  Step 2 -- Delete all existing CDC streams
###################################################

echo ""
echo "Deleting existing CDC change data streams .."
echo ""

STREAM_IDS=$($YB_ADMIN --master_addresses $MASTERS \
   list_change_data_streams 2>/dev/null \
   | grep -oP 'stream_id: "\K[^"]+' || true)

if [ -z "$STREAM_IDS" ]; then
   echo "   (none found)"
else
   for STREAM_ID in $STREAM_IDS
      do
      echo "   Deleting stream: $STREAM_ID .."
      $YB_ADMIN --master_addresses $MASTERS \
         delete_cdc_stream $STREAM_ID
      done
fi

echo ""


###################################################
#  Step 3 -- Create a fresh CDC stream
###################################################

echo ""
echo "Creating new CDC change data stream for ysql.$DATABASE_NAME .."
echo ""

$YB_ADMIN --master_addresses $MASTERS \
   create_change_data_stream ysql.$DATABASE_NAME

echo ""


###################################################
#  Step 4 -- Truncate the Debezium client trace file
###################################################

TRACE_FILE="$PROJECT_ROOT/82_debezium_client.trace.txt"
if [ -f "$TRACE_FILE" ]; then
   echo "Truncating trace file: $TRACE_FILE .."
   > "$TRACE_FILE"
fi

echo ""


###################################################
#  Done
###################################################

echo ""
echo "=============================================="
echo "  Demo reset complete."
echo ""
echo "  Next: start Debezium with"
echo "     bash '90 - Start Debezium server in foreground.sh'"
echo "=============================================="
echo ""
echo ""
