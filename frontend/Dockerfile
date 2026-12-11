FROM debian:trixie-slim AS build
ARG FLUTTER_VERSION=3.38.7
ENV CI=true FLUTTER_SUPPRESS_ANALYTICS=true PATH="/opt/flutter/bin:$PATH"
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git unzip xz-utils && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch "$FLUTTER_VERSION" https://github.com/flutter/flutter.git /opt/flutter \
    && flutter config --no-analytics \
    && flutter precache --web
WORKDIR /app
COPY frontend/pubspec.yaml frontend/pubspec.lock ./
RUN flutter pub get --enforce-lockfile
COPY frontend/ .
RUN flutter build web --release --no-pub --no-web-resources-cdn

FROM nginx:1.28-alpine
COPY --from=build /app/build/web /usr/share/nginx/html
COPY infrastructure/nginx/dev.conf /etc/nginx/conf.d/default.conf
