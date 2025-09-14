locals {
  name              = var.project_name
  region            = var.region
  fe_container_name = "react_fe"
  be_container_name = "fastapi_be"
  container_port    = 80

}
