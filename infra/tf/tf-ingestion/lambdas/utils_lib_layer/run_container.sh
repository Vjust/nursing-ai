# docker run --rm -v "$(pwd):/local" lambda-layer-builder bash -c "cp -r /opt/python /local/"
docker run --rm --entrypoint bash -v "$(pwd):/local" utils-layer-builder -c "cp -r /opt/python /local/"
zip -r ../utils_lib_layer.zip  python/
