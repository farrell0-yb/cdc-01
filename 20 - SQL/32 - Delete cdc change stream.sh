#!/usr/bin/bash


#  Delete a CDC change data stream
#


###################################################


SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
source "$PROJECT_ROOT/properties.ini"


#  Find yb-admin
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


###################################################


echo ""
echo ""
echo "Delete CDC change data stream .."
echo ""

#  List existing streams first
#
echo "Current streams:"
echo ""
$YB_ADMIN --master_addresses $MASTERS \
   list_change_data_streams
echo ""

#  Prompt for stream ID
#
read -p "Enter the CDC Stream ID to delete: " STREAM_ID

if [ -z "$STREAM_ID" ]; then
   echo ""
   echo "No Stream ID entered. Aborting."
   echo ""
   echo ""
   exit 1
fi

echo ""
read -p "Are you sure you want to delete stream '$STREAM_ID'? (y/n): " CONFIRM

if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
   echo ""
   echo "Cancelled."
   echo ""
   echo ""
   exit 0
fi

echo ""
echo "Deleting stream: $STREAM_ID"
echo ""

$YB_ADMIN --master_addresses $MASTERS \
   delete_cdc_stream $STREAM_ID

echo ""
echo ""
