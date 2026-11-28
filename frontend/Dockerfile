# Interface web : build Vite, puis fichiers statiques servis par nginx.
FROM node:24-alpine AS build

WORKDIR /app/frontend

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Adresses de l'API vues par le navigateur (figées dans le bundle au build).
ARG VITE_API_URL=http://localhost:8000/api
ARG VITE_WS_URL=ws://localhost:8000/ws
ENV VITE_API_URL=$VITE_API_URL \
    VITE_WS_URL=$VITE_WS_URL

RUN npm run build

FROM nginx:1.27-alpine

COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/frontend/dist /usr/share/nginx/html

EXPOSE 80
