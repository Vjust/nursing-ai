# A script to trigger step-function ingestion:
# this script expects a folder called "orig" containing *.pdf files to upload to S3
# It generates a random number, and creates a folder with that (random) name in S3
# and uploads file into that folder.
#rand=$RANDOM
rand=test-02
date
for i in test-02/*.pdf
do
    fname=$(basename $i .pdf)
    #newname="$fname"_"$rand.pdf"
    newname=$i
    echo "copying to S3 : $i $newname; sleeping 10; hit Ctrl-C to stop"
    sleep 10
    echo $newname
    aws s3 cp "$i" "s3://nursing-ai-dev-input-002/$rand/$newname"
done
date
