# Stage 1: build the Vite / React app
FROM node:20-alpine AS build
WORKDIR /app

# same-origin (default): the app calls /api and /ws on the address the page was opened from, so one build works
# on localhost, a LAN address, a domain or a tunnel. A full URL (http://host:8000) still works for a separate API.
# No API keys are baked in: the Google Maps browser key comes from the backend at runtime (/api/public-config).
ARG VITE_API_BASE_URL=same-origin
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_API_URL=$VITE_API_BASE_URL
# The voice test transcript panel (testing only); off unless exactly "true".
ARG VITE_VOICE_TEST_TRANSCRIPT=false
ENV VITE_VOICE_TEST_TRANSCRIPT=$VITE_VOICE_TEST_TRANSCRIPT
ARG VITE_TRIP_AREA_RADIUS_KM=60
ENV VITE_TRIP_AREA_RADIUS_KM=$VITE_TRIP_AREA_RADIUS_KM

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

# .dockerignore keeps .env* out, so a local dev .env never reaches the build
COPY . .
RUN npm run build

# Stage 2: serve the build with nginx (SPA routing: frontend/nginx.conf)
FROM nginx:1.27-alpine
WORKDIR /usr/share/nginx/html
RUN rm -rf ./*
COPY --from=build /app/dist .
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
