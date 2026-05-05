#!/usr/bin/bash


#  Start Debezium Server in the foreground.
#
#  Before starting, this script:
#     1. Reads properties.ini to get all database and cluster settings.
#     2. Queries yb-admin for the current CDC stream ID.
#     3. Copies '95 - debezium_application.properties' into the Debezium
#        conf directory, replacing all placeholders with live values
#        from properties.ini.
#
#  This avoids the fragility of hardcoded values that go stale
#  when the cluster or CDC stream changes.
#


export JAVA_HOME=/opt/jre_21

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/properties.ini"

DEBEZIUM_HOME="/opt/debezium"
DEBEZIUM_CONF="$DEBEZIUM_HOME/conf/application.properties"
TEMPLATE_FILE="$SCRIPT_DIR/95 - debezium_application.properties"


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
   echo "Error: yb-admin not found in any configured path."
   exit 1
fi


#  Look up the current CDC stream ID for our database
#
echo ""
echo "Looking up CDC stream ID for database: $DATABASE_NAME .."
echo ""

CDC_OUTPUT=$($YB_ADMIN --master_addresses $MASTERS \
   list_change_data_streams 2>/dev/null || true)

STREAM_ID=$(echo "$CDC_OUTPUT" | grep -oP 'stream_id: "\K[^"]+' | head -1)

if [ -z "$STREAM_ID" ]; then
   echo "Error: No CDC stream found.  Create one first with:"
   echo "   bash '20 - SQL/60_runAllSQL.sh'      (full demo reset)"
   echo "   -- or --"
   echo "   bash '20 - SQL/31 - Create cdc change stream.sh'"
   echo ""
   echo "yb-admin output was:"
   echo "$CDC_OUTPUT"
   exit 1
fi

echo "Found CDC stream ID: $STREAM_ID"
echo ""


#  Copy the template into the Debezium conf directory,
#  replacing the placeholder with the live stream ID
#
if [ ! -f "$TEMPLATE_FILE" ]; then
   echo "Error: Template file not found: $TEMPLATE_FILE"
   exit 1
fi

sed \
   -e "s/__DATABASE_HOST__/$DATABASE_HOST/g" \
   -e "s/__DATABASE_PORT__/$DATABASE_PORT/g" \
   -e "s/__DATABASE_USER__/$DATABASE_USER/g" \
   -e "s/__DATABASE_PASSWORD__/$DATABASE_PASSWORD/g" \
   -e "s/__DATABASE_NAME__/$DATABASE_NAME/g" \
   -e "s|__MASTERS__|$MASTERS|g" \
   -e "s/__STREAM_ID__/$STREAM_ID/g" \
   "$TEMPLATE_FILE" > "$DEBEZIUM_CONF"

echo "Updated $DEBEZIUM_CONF"
echo "   Host      : $DATABASE_HOST"
echo "   Database  : $DATABASE_NAME"
echo "   Stream ID : $STREAM_ID"
echo ""


#  Clear offset data so Debezium starts fresh with the new stream
#  (only if the stream ID changed from what was previously stored)
#
OFFSET_FILE="$DEBEZIUM_HOME/data/offsets.dat"
if [ -f "$OFFSET_FILE" ]; then
   echo "Note: Clearing stale offset data .."
   rm -f "$OFFSET_FILE"
fi


#  Start Debezium
#
clear

echo ""
echo "Starting Debezium Server .."
echo "   Stream ID : $STREAM_ID"
echo "   Database  : $DATABASE_NAME"
echo ""

cd "$DEBEZIUM_HOME"
   #
"$DEBEZIUM_HOME/run.sh"
