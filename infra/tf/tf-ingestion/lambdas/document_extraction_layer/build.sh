# docker buildx build --platform linux/amd64 -t document-extraction-layer-builder .
# rm -rf python/
# docker run --rm --entrypoint bash -v "$(pwd):/local" document-extraction-layer-builder -c "cp -r /opt/python /local/"
# zip -r ../document_extraction_layer.zip  python/


# PURPOSE: generate a new layer zip file for linux
ZIP_NAME=../document_extraction_layer.zip

echo "cleaning python folder, press Enter to continue , Ctrl-C to abort"
read x
rm -rf python
docker buildx build --load --platform linux/amd64 -t document-extraction-layer-builder .

echo "generating python folder with libs from requirements.txt, by running container (sleep)"
sleep 3

docker run --rm --entrypoint bash -v "$(pwd):/local" document-extraction-layer-builder -c "cp -r /opt/python /local/"

echo "zipping up the file .. to $ZIP_NAME. sleep"
sleep 3
zip -r $ZIP_NAME  python/

echo "zip $ZIP_NAME  generated"
ls -l $ZIP_NAME
unzip -l $ZIP_NAME | head -5
