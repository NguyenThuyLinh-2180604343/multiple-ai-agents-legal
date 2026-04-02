#!/bin/bash

echo "Start deploy..."

if [ $ENV == "prod" ]
then
  echo "Deploy to production"
  rm -rf /var/www/html/*
fi

docker build -t myapp
docker run -d -p 80:80 myapp
