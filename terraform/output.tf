output "public_ip" {
  value = aws_eip.web.public_ip
}

output "instance_id" {
  value = aws_instance.web.id
}

output "ssh_command" {
  value = "ssh -i ~/.ssh/devops-notes.pem ec2-user@${aws_eip.web.public_ip}"
}