FROM php:8.2-cli-alpine

# Установка зависимостей Alpine
RUN apk add --no-cache \
    bash \
    git \
    unzip \
    curl \
    libpng-dev \
    libxml2-dev \
    zip \
    libzip-dev \
    oniguruma-dev \
    python3 \
    py3-pip \
    py3-virtualenv \
    flac \
    zstd \
    build-base \
    linux-headers \
    && docker-php-ext-install pdo_mysql mbstring exif pcntl bcmath gd zip

# Composer
COPY --from=composer:latest /usr/bin/composer /usr/bin/composer

# Python библиотеки
RUN pip3 install --break-system-packages pyzstd || pip3 install pyzstd

# php.ini для больших файлов
COPY backend/php.ini /usr/local/etc/php/php.ini

WORKDIR /var/www/html

# Entrypoint
COPY backend/entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]