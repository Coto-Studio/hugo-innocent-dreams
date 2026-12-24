FROM ghcr.io/gohugoio/hugo:v0.172.4 AS build

ARG ENVIRONMENT=main

ADD --chown=hugo:hugo . . 

RUN hugo mod get && \
    hugo --minify --environment $ENVIRONMENT

FROM lipanski/docker-static-website:latest

LABEL org.opencontainers.image.source="https://github.com/Coto-Studio/hugo-innocent-dreams.git"

ADD httpd.conf .

COPY --from=build /project/public .

CMD ["/busybox-httpd", "-f", "-v", "-p", "3000", "-c", "/home/static/httpd.conf"]
