# Use official PostgreSQL 16 image
FROM postgres:16

# Install PostGIS and dependencies
RUN apt-get update && apt-get install -y \
    postgis postgresql-16-postgis-3 \
    && rm -rf /var/lib/apt/lists/*

# Copy init.sql that will enable PostGIS extension
COPY init.sql /docker-entrypoint-initdb.d/
