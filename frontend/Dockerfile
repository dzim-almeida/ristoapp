FROM node:22-alpine

WORKDIR /app

# Install dependencies first so this layer is cached until package.json or the lock changes
COPY package.json package-lock.json ./
RUN npm ci

# Copy the rest of the project (src/ is excluded by .dockerignore and mounted by compose in dev)
COPY . .

EXPOSE 5173

# Run the Vite dev server
CMD ["npm", "run", "dev", "--", "--host"]
