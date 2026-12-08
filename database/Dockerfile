FROM mysql:8.4

ENV MYSQL_ROOT_PASSWORD=root \
    MYSQL_ROOT_HOST=% \
    MYSQL_DATABASE=digital_library

COPY database.sql /docker-entrypoint-initdb.d/01-schema.sql

EXPOSE 3306
