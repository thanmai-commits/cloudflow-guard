#!/usr/bin/env bash
# From a reviewed checkout, with cloudflow installed and dedicated Floci healthy.
set -euo pipefail
root="reports/demo-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
cloudflow version
# Keep the machine-specific executable path out of the recording.
cloudflow doctor | tail -n 1
cloudflow validate scenarios/duplicate-order.yaml
cat scenarios/duplicate-order.yaml

buggy=0
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir "$root/buggy" || buggy=$?
echo "Buggy exit $buggy"
test "$buggy" -eq 1
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir "$root/safe"
echo "Safe exit $?"

for worker in buggy safe; do
  python -m json.tool "$root/$worker"/*/report.json
  python -c 'from xml.etree import ElementTree as ET
import sys
suite = ET.parse(sys.argv[1])
ET.indent(suite)
print(ET.tostring(suite.getroot(), encoding="unicode"))' "$root/$worker"/*/junit.xml
done
