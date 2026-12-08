#!/bin/sh
# Builds aircore.zip, the file a release carries: the contents of the integration folder
# at the top level, which is where HACS and the Marketplace unpack it from.
set -e

cd "$(dirname "$0")/.."
rm -f aircore.zip
cd custom_components/aircore
zip -q -r ../../aircore.zip . -x '*__pycache__*' -x '*.pyc' -x '.DS_Store'
cd ../..
echo "aircore.zip: $(unzip -l aircore.zip | tail -1 | awk '{print $2}') files"
