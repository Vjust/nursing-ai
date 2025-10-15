# Usage :
# set "rand" to a target folder name in S3, pick a new folder to make names unique (if needed)
# this expects the pdfs to be in the inputs-qa/pdf folder
rand=qa4
date
for i in inputs-qa/pdf/*.pdf
do
    fname=$(basename "$i")
    echo "copying to S3 : $i newname:$fname; sleeping 10; hit Ctrl-C to stop"
    sleep 5
    aws s3 cp "$i" "s3://nursing-ai-qa-input/$rand/$fname"
done
date
