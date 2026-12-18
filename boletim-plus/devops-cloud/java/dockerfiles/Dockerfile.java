FROM eclipse-temurin:21-jdk-alpine AS build
WORKDIR /app
COPY gradlew settings.gradle.kts build.gradle.kts ./
COPY gradle ./gradle
RUN chmod +x gradlew && ./gradlew dependencies --no-daemon -q > /dev/null
COPY src ./src
RUN ./gradlew bootJar --no-daemon -q

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
RUN addgroup -S boletim && adduser -S -G boletim -u 1001 boletim
COPY --from=build /app/build/libs/boletim-plus-*.jar app.jar
USER boletim
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
