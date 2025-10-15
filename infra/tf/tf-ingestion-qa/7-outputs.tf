output "bucket_name" {
  value = aws_s3_bucket.pdf_in.bucket
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.ingestion_pipeline.arn
}

output "event_rule_arn" {
  value = aws_cloudwatch_event_rule.s3_object_created_pdf.arn
}
