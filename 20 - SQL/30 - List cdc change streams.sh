#!/usr/bin/bash


###################################################


#  List all CDC change data streams
#

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
source "$PROJECT_ROOT/properties.ini"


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


###################################################


echo ""
echo ""
echo "Listing CDC change data streams .."
echo ""

$YB_ADMIN --master_addresses $MASTERS \
   list_change_data_streams

echo ""
echo "==================================================="
echo ""


#  Get details for each stream
#
echo ""
echo "Getting details for each stream .."
echo ""

STREAM_IDS=$($YB_ADMIN --master_addresses $MASTERS \
   list_change_data_streams 2>/dev/null | grep -oP 'stream_id: "\K[^"]+')


for STREAM_ID in $STREAM_IDS
   do

   echo "Stream: $STREAM_ID"
   echo ""
   $YB_ADMIN --master_addresses $MASTERS \
      get_change_data_stream_info $STREAM_ID
   echo ""

   done
