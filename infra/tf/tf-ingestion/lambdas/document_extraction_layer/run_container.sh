docker run --rm --entrypoint bash -v "$(pwd):/local" document-extraction-layer-builder -c "cp -r /opt/python /local/"
zip -r ../document_extraction_layer.zip  python/
