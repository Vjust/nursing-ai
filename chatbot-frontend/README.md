# Grady Nurse Chatbot React Frontend

A React TypeScript frontend for the Grady Nurse Chatbot with timestamp functionality, feedback buttons, and citation links.

## Features

- Modern React TypeScript implementation
- Timestamp display for chat messages
- Feedback buttons (thumbs up/down) for user responses
- Citation links for system responses
- Responsive design with collapsible sidebar
- Styled components for better maintainability

## Local Development

### Prerequisites

- Node.js (v14 or higher)
- npm or yarn

### Installation

1. Clone the repository
2. Navigate to the project directory
3. Install dependencies:

```bash
npm install
# or
yarn install
```

### Running the Development Server

```bash
npm start
# or
yarn start
```

The application will be available at http://localhost:3000.

### local running tests
```bash
npm run test
```


### Building for Production

```bash
npm run build
# or
yarn build
```

## Docker Deployment

This project includes Docker configuration for easy deployment.

### Using Docker Compose (Recommended)

1. Make sure you have Docker and Docker Compose installed
2. Navigate to the project directory
3. Run:

```bash
docker-compose up -d
```

The application will be available at https://gmh.dev.atayocloud.com.

### Using Docker Directly

1. Build the Docker image:

```bash
docker build -t chatbot-frontend .
```

2. Run the container:

```bash
docker run -p 8080:80 -d chatbot-frontend
```

The application will be available at https://gmh.dev.atayocloud.com.

## AWS Deployment

For AWS deployment, you can use:

1. **Amazon ECR** for storing the Docker image
2. **Amazon ECS** or **AWS Fargate** for running the container
3. **AWS Elastic Beanstalk** for a managed deployment experience

### AWS ECR and ECS Deployment Steps

1. Create an ECR repository:

```bash
aws ecr create-repository --repository-name chatbot-frontend
```

2. Authenticate Docker to your ECR registry:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com
```

3. Tag your Docker image:

```bash
docker tag chatbot-frontend:latest <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com/chatbot-frontend:latest
```

4. Push the image to ECR:

```bash
docker push <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com/chatbot-frontend:latest
```

5. Create an ECS cluster, task definition, and service using the AWS Console or CLI to deploy your container.

## Project Structure

```
src/
├── components/
│   ├── Chat/
│   │   ├── ChatInput.tsx
│   │   ├── Message.tsx
│   │   ├── SuggestionButton.tsx
│   │   ├── index.tsx
│   │   └── styles.ts
│   ├── Layout/
│   │   ├── index.tsx
│   │   └── styles.ts
│   └── Sidebar/
│       ├── index.tsx
│       └── styles.ts
├── styles/
│   ├── GlobalStyles.ts
│   └── theme.ts
├── types/
│   └── index.ts
├── utils/
│   └── index.ts
├── App.tsx
└── index.tsx
