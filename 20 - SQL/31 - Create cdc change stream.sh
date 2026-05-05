#!/usr/bin/bash



############################################


#  Create a CDC change data stream
#

clear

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


############################################


echo ""
echo ""
echo "Create CDC change data stream .."
echo "   Database: $DATABASE_NAME"
echo "==================================================="
echo ""

$YB_ADMIN --master_addresses $MASTERS \
   create_change_data_stream ysql.$DATABASE_NAME

echo ""
echo "Next steps:"
echo ""
echo "   bash '90 - Start Debezium server in foreground.sh'"
echo "   (stream ID will be picked up automatically)"
echo ""
echo ""
