#!/bin/bash

set -e

CUSTOM_DIR="/var/www/custom"
HTML_DIR="/var/www/html"

if [ ! -f "$HTML_DIR/artisan" ]; then
    echo "Installing Laravel..."
    composer create-project --prefer-dist laravel/laravel:^10.0 "$HTML_DIR"
    
    cd "$HTML_DIR"
    
    composer require laravel/sanctum
    
    php artisan vendor:publish --provider="Laravel\Sanctum\SanctumServiceProvider" --force
    
    echo "Copying custom files..."
    cp -r "$CUSTOM_DIR/app/Models/." app/Models/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/app/Http/Controllers/." app/Http/Controllers/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/database/migrations/." database/migrations/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/routes/." routes/ 2>/dev/null || true
    
    mkdir -p storage/app/public/compressed
    mkdir -p storage/app/public/uploads
    chmod -R 775 storage bootstrap/cache
    
    php artisan key:generate
    
    sed -i "s/DB_CONNECTION=.*/DB_CONNECTION=mysql/" .env
    sed -i "s/DB_HOST=.*/DB_HOST=${DB_HOST:-db}/" .env
    sed -i "s/DB_PORT=.*/DB_PORT=${DB_PORT:-3306}/" .env
    sed -i "s/DB_DATABASE=.*/DB_DATABASE=${DB_DATABASE:-compression_db}/" .env
    sed -i "s/DB_USERNAME=.*/DB_USERNAME=${DB_USERNAME:-laravel}/" .env
    sed -i "s/DB_PASSWORD=.*/DB_PASSWORD=${DB_PASSWORD:-laravelpass}/" .env
    
    echo "Waiting for MySQL..."
    until php -r "new PDO('mysql:host=${DB_HOST:-db};port=${DB_PORT:-3306}', '${DB_USERNAME:-laravel}', '${DB_PASSWORD:-laravelpass}');" 2>/dev/null; do
        sleep 2
    done
    
    php artisan migrate --force
    php artisan storage:link --force
    
    echo "Laravel installation complete!"
else
    cd "$HTML_DIR"
    
    cp -r "$CUSTOM_DIR/app/Models/." app/Models/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/app/Http/Controllers/." app/Http/Controllers/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/database/migrations/." database/migrations/ 2>/dev/null || true
    cp -r "$CUSTOM_DIR/routes/." routes/ 2>/dev/null || true
    
    echo "Waiting for MySQL..."
    until php -r "new PDO('mysql:host=${DB_HOST:-db};port=${DB_PORT:-3306}', '${DB_USERNAME:-laravel}', '${DB_PASSWORD:-laravelpass}');" 2>/dev/null; do
        sleep 2
    done
    
    php artisan migrate --force
    chmod -R 775 storage bootstrap/cache
fi

echo "Starting Laravel server..."
php artisan serve --host=0.0.0.0 --port=8000