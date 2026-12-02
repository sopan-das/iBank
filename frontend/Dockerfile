FROM node:20-alpine
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
# The API address is baked in at build time (browser calls the backend directly)
ARG NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build
CMD ["npm", "start"]
