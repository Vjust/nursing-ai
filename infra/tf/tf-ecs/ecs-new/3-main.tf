######################################################
######################## VPC #########################
######################################################




######################################################
######################## ECS #########################
######################################################
module "ecs" {
  source  = "terraform-aws-modules/ecs/aws"
  version = "6.2.2"

  cluster_name              = "${var.project_name}-${var.environment}-ecs-cluster"
  cloudwatch_log_group_name = "/ecs/${var.project_name}-${var.environment}-app1"
  # Cluster capacity providers
  create_task_exec_iam_role = false
  default_capacity_provider_strategy = {
    FARGATE = {
      weight = 50 # weight is irrelevant with a single provider, but must be >0
      base   = 20 # no forced base; all tasks placed on Fargate
    }
  }
  services = {
    ecsdemo-frontend = {
      create_iam_role       = false
      network_mode          = "awsvpc"
      platform_version      = "LATEST" # optional; explicit is fine
      create_security_group = true

      # Ingress only from ALB app1
      security_group_ingress_rules = {
        from_alb = {
          description                  = "Only ALB app1 to tasks"
          ip_protocol                  = "tcp"
          from_port                    = 80
          to_port                      = 80
          referenced_security_group_id = module.alb.security_group_id
        }
      }
      security_group_egress_rules = {
        all_traffic = {

          # If you need to specify ports, uncomment below and change the ip_protocol = "-1"
          # from_port   = 0
          # to_port     = 0
          ip_protocol = "-1"
          cidr_ipv4   = "0.0.0.0/0"
        }
      }
      cpu    = 1024
      memory = 4096
      # subnet_ids       = var.private_subnets
      subnet_ids       = var.private_subnets
      assign_public_ip = false

      # In case we need the task to have permission over other AWS services
      # tasks_iam_role_name        = "${local.name}-tasks"
      # tasks_iam_role_description = "Example tasks IAM role for ${local.name}"
      # tasks_iam_role_policies = {
      #   ReadOnlyAccess = "arn:aws:iam::aws:policy/ReadOnlyAccess"
      # }
      # tasks_iam_role_statements = [
      #   {
      #     actions   = ["s3:List*"]
      #     resources = ["arn:aws:s3:::*"]
      #   }
      # ]

      availability_zone_rebalancing = "ENABLED"
      load_balancer = {
        service = {
          target_group_arn = module.alb.target_groups["tg_app1"].arn
          container_name   = "nginx"
          container_port   = "80"
        }
      }
      container_definitions = {
        nginx = {
          cpu       = 512
          memory    = 1024
          essential = true
          image     = "public.ecr.aws/nginx/nginx:latest"
          portMappings = [
            {
              name          = "nginx"
              containerPort = 80
              hostPort      = 80
              protocol      = "tcp"
            }
          ]
          readonlyRootFilesystem = false
          linuxParameters = {
            capabilities = {
              add = []
              drop = [
                "NET_RAW"
              ]
            }
          }
          restartPolicy = {
            enabled              = true
            ignoredExitCodes     = [1]
            restartAttemptPeriod = 60
          }
          memoryReservation = 100
        }
      }
    }
  }

  tags = var.tags
}


module "ecs_app2" {
  source  = "terraform-aws-modules/ecs/aws"
  version = "6.2.2"

  cluster_name              = "${var.project_name}-${var.environment}-ecs-cluster-2"
  cloudwatch_log_group_name = "/ecs/${var.project_name}-${var.environment}-app2"

  # Cluster capacity providers
  default_capacity_provider_strategy = {
    FARGATE = {
      weight = 1 # weight is irrelevant with a single provider, but must be >0
      base   = 0 # no forced base; all tasks placed on Fargate
    }
  }
  services = {
    ecsdemo-backend = {
      create_iam_role       = false
      network_mode          = "awsvpc"
      platform_version      = "LATEST"
      create_security_group = true

      # Ingress only from ALB app2
      security_group_ingress_rules = {
        from_alb = {
          description                  = "Only ALB app2 to tasks"
          ip_protocol                  = "tcp"
          from_port                    = 80
          to_port                      = 80
          referenced_security_group_id = module.alb.security_group_id
        }
      }
      security_group_egress_rules = {
        all_egress = {
          ip_protocol = "-1"
          cidr_ipv4   = "0.0.0.0/0"
        }
      }
      cpu              = 1024
      memory           = 4096
      subnet_ids       = var.private_subnet_ids
      assign_public_ip = false

      availability_zone_rebalancing = "ENABLED"
      load_balancer = {
        service = {
          target_group_arn = module.alb.target_groups["tg_app2"].arn
          container_name   = "nginx"
          container_port   = 80
        }
      }

      container_definitions = {
        nginx = {
          cpu       = 512
          memory    = 1024
          essential = true
          image     = "nginxdemos/hello:latest"
          portMappings = [
            {
              name          = "nginx"
              containerPort = 80
              hostPort      = 80
              protocol      = "tcp"
            }
          ]
          readonlyRootFilesystem = false
          linuxParameters = {
            capabilities = {
              add = []
              drop = [
                "NET_RAW"
              ]
            }
          }
          restartPolicy = {
            enabled              = true
            ignoredExitCodes     = [1]
            restartAttemptPeriod = 60
          }
          memoryReservation = 100
        }
      }
    }
  }
}

##########################################
######## Application Loadbalancer ########
##########################################
module "alb" {
  source  = "terraform-aws-modules/alb/aws"
  version = "~> 9.0"

  name               = local.name
  load_balancer_type = "application"
  vpc_id             = var.vpc_id
  internal           = true
  subnets            = var.private_subnets

  # Only API GW VPC Link can hit the ALB
  security_group_ingress_rules = {
    from_apigw_vpclink_80 = {
      description                  = "API GW to ALB (app1)"
      ip_protocol                  = "tcp"
      from_port                    = 80
      to_port                      = 80
      referenced_security_group_id = aws_security_group.apigw_vpclink.id
    }
    from_apigw_vpclink_8080 = {
      description                  = "API GW to ALB (app2)"
      ip_protocol                  = "tcp"
      from_port                    = 8080
      to_port                      = 8080
      referenced_security_group_id = aws_security_group.apigw_vpclink.id
    }
  }
  security_group_egress_rules = {
    all = { ip_protocol = "-1", cidr_ipv4 = "0.0.0.0/0" }
  }

  listeners = {
    # APP1 listener on :80 -> tg_app1
    ex_http = {
      port           = 80
      protocol       = "HTTP"
      fixed_response = { content_type = "text/plain", message_body = "404", status_code = "404" }
      rules = {
        all = {
          priority   = 1
          actions    = [{ type = "forward", target_group_key = "tg_app1" }]
          conditions = [{ path_pattern = { values = ["/*"] } }]
        }
      }
    }

    # APP2 listener on :8080 -> tg_app2 (using only 1 cluster)
    ex_http_app2 = {
      port           = 8080
      protocol       = "HTTP"
      fixed_response = { content_type = "text/plain", message_body = "404", status_code = "404" }
      rules = {
        all = {
          priority   = 1
          actions    = [{ type = "forward", target_group_key = "tg_app2" }]
          conditions = [{ path_pattern = { values = ["/*"] } }]
        }
      }
    }
  }

  target_groups = {
    tg_app1 = {
      backend_protocol  = "HTTP"
      backend_port      = 80
      target_type       = "ip"
      create_attachment = false
      health_check      = { enabled = true, path = "/", protocol = "HTTP", matcher = "200" }
    }
    tg_app2 = {
      backend_protocol  = "HTTP"
      backend_port      = 80
      target_type       = "ip"
      create_attachment = false
      health_check      = { enabled = true, path = "/", protocol = "HTTP", matcher = "200" }
    }
  }
}


######################################################
################### AWS API Gateway ##################
######################################################
# New SG for the API Gateway VPC Link ENIs
resource "aws_security_group" "apigw_vpclink" {
  name        = "${var.project_name}-${var.environment}-apigw-vpclink"
  description = "ENIs used by API Gateway VPC Link"
  vpc_id      = var.vpc_id

  # SGs are stateful; only egress is needed
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}

module "api" {
  source  = "terraform-aws-modules/apigateway-v2/aws"
  version = "5.3.1"

  name             = "${var.project_name}-${var.environment}-api"
  protocol_type    = "HTTP"
  hosted_zone_name = "062025572888.nursingai.gmh.edu"
  domain_name      = "api-dev.nursingai.gmh.edu"
  vpc_links = {
    vpclink = {
      name               = "${var.project_name}-${var.environment}-vpclink"
      subnet_ids         = var.private_subnets
      security_group_ids = [aws_security_group.apigw_vpclink.id]
    }
  }
  routes = {
    # /app1 -> ALB listener :80
    "ANY /app1" = {
      integration = {
        type                   = "HTTP_PROXY"
        connection_type        = "VPC_LINK"
        vpc_link_key           = "vpclink"
        method                 = "ANY"
        uri                    = module.alb.listeners["ex_http"].arn
        payload_format_version = "1.0"
        timeout_milliseconds   = 29000
        request_parameters     = { "overwrite:path" = "/" }
      }
    }
    "ANY /app1/{proxy+}" = {
      integration = {
        type                   = "HTTP_PROXY"
        connection_type        = "VPC_LINK"
        vpc_link_key           = "vpclink"
        method                 = "ANY"
        uri                    = module.alb.listeners["ex_http"].arn
        payload_format_version = "1.0"
        timeout_milliseconds   = 29000
        request_parameters     = { "overwrite:path" = "/$request.path.proxy" }
      }
    }

    # /app2 -> ALB listener :8080
    "ANY /app2" = {
      integration = {
        type                   = "HTTP_PROXY"
        connection_type        = "VPC_LINK"
        vpc_link_key           = "vpclink"
        method                 = "ANY"
        uri                    = module.alb.listeners["ex_http_app2"].arn
        payload_format_version = "1.0"
        timeout_milliseconds   = 29000
        request_parameters     = { "overwrite:path" = "/" }
      }
    }
    "ANY /app2/{proxy+}" = {
      integration = {
        type                   = "HTTP_PROXY"
        connection_type        = "VPC_LINK"
        vpc_link_key           = "vpclink"
        method                 = "ANY"
        uri                    = module.alb.listeners["ex_http_app2"].arn
        payload_format_version = "1.0"
        timeout_milliseconds   = 29000
        request_parameters     = { "overwrite:path" = "/$request.path.proxy" }
      }
    }
  }
}
