# Interface web : build Vite, puis fichiers statiques servis par nginx.
FROM node:24-alpine AS build

WORKDIR /app/frontend

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Chemins relatifs : nginx transmet /api et /ws au backend (docker/nginx.conf), et
# ws.ts complète /ws avec l'hôte de la page. Le même build marche en localhost et
# depuis un autre appareil du réseau local.
ARG VITE_API_URL=/api
ARG VITE_WS_URL=/ws
ENV VITE_API_URL=$VITE_API_URL \
    VITE_WS_URL=$VITE_WS_URL

RUN npm run build

FROM nginx:1.27-alpine

COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/proxy-headers.inc /etc/nginx/conf.d/proxy-headers.inc
COPY --from=build /app/frontend/dist /usr/share/nginx/html

EXPOSE 80
