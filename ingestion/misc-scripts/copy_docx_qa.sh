# Usage :
# set "rand" to a target folder name in S3, pick a new folder to make names unique (if needed)
# this expects the docx files to be in the inputs-qa/docx folder
rand=qa4
date
for i in inputs-qa/docx/*.docx
do
    fname=$(basename "$i")
    echo "copying to S3 : $i newname:$fname; sleeping 5; hit Ctrl-C to stop"
    sleep 5
    aws s3 cp "$i" "s3://nursing-ai-qa-input/$rand/$fname"
    #echo 'aws s3 cp "$i" "s3://nursing-ai-qa-input/$rand/$newname'
done
date
