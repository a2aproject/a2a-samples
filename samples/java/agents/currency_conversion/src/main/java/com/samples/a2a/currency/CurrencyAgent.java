package com.samples.a2a.currency;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;

import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.inject.Produces;
import org.a2aproject.sdk.server.PublicAgentCard;
import org.a2aproject.sdk.server.agentexecution.AgentExecutor;
import org.a2aproject.sdk.server.agentexecution.RequestContext;
import org.a2aproject.sdk.server.tasks.AgentEmitter;
import org.a2aproject.sdk.spec.AgentCapabilities;
import org.a2aproject.sdk.spec.AgentCard;
import org.a2aproject.sdk.spec.AgentInterface;
import org.a2aproject.sdk.spec.AgentSkill;
import org.a2aproject.sdk.spec.Message;
import org.a2aproject.sdk.spec.TextPart;
import org.a2aproject.sdk.spec.TransportProtocol;
import org.eclipse.microprofile.config.inject.ConfigProperty;

@ApplicationScoped
public class CurrencyAgent implements AgentExecutor {
    // Illustrative units per USD. Fixed rates keep the sample reproducible offline.
    private static final Map<String, BigDecimal> RATES = Map.of(
            "USD", BigDecimal.ONE, "EUR", new BigDecimal("0.90"), "GBP", new BigDecimal("0.75"));
    private static final Pattern SOURCE = Pattern.compile(
            "(?:convert +)?([0-9]{1,12}(?:\\.[0-9]{1,2})?) +([a-z]{3})",
            Pattern.CASE_INSENSITIVE);

    private static final Pattern REQUEST = Pattern.compile(SOURCE.pattern() + " +to +([a-z]{3})",
            Pattern.CASE_INSENSITIVE);

    @Produces
    @PublicAgentCard
    public AgentCard card(@ConfigProperty(name = "quarkus.http.port") int port) {
        return AgentCard.builder()
                .name("Currency converter")
                .description("Convert amounts using fixed demonstration rates.")
                .version("1.0.0")
                .supportedInterfaces(List.of(new AgentInterface(
                        TransportProtocol.JSONRPC.asString(), "http://localhost:" + port)))
                .capabilities(AgentCapabilities.builder().build())
                .defaultInputModes(List.of("text/plain"))
                .defaultOutputModes(List.of("text/plain"))
                .skills(List.of(AgentSkill.builder()
                        .id("convert")
                        .name("Convert currencies")
                        .description("Convert between USD, EUR and GBP.")
                        .tags(List.of("currency", "conversion"))
                        .examples(List.of("100 USD to EUR", "Convert 2.50 GBP to USD"))
                        .build()))
                .build();
    }

    @Override
    public void execute(RequestContext context, AgentEmitter emitter) {
        emitter.startWork();
        String input = context.getUserInput().strip();
        // Keep the pending amount and source on the task so concurrent users stay independent.
        var task = context.getTask();
        if (task != null && task.history() != null && input.matches("[a-zA-Z]{3}")) {
            var history = task.history();
            for (int i = history.size() - 1; i >= 0; i--) {
                var message = history.get(i);
                if (message.role() == Message.Role.ROLE_AGENT) {
                    var metadata = message.metadata();
                    if (metadata != null && metadata.get("source") instanceof String source) {
                        input = source + " to " + input;
                    }
                    break;
                }
            }
        }
        var partial = SOURCE.matcher(input);
        if (partial.matches() && RATES.containsKey(partial.group(2).toUpperCase(Locale.ROOT))) {
            var prompt = new TextPart("Which target currency? Reply with USD, EUR or GBP.");
            emitter.requiresInput(emitter.newAgentMessage(List.of(prompt), Map.of("source", input)));
            return;
        }
        var result = convert(input);
        if (result.isEmpty()) {
            var prompt = new TextPart("Send a complete conversion such as 100 USD to EUR. "
                    + "Use USD, EUR or GBP and up to two decimal places.");
            emitter.requiresInput(emitter.newAgentMessage(List.of(prompt), null));
            return;
        }
        emitter.addArtifact(List.of(new TextPart(result.get())));
        emitter.complete();
    }

    static Optional<String> convert(String input) {
        var match = REQUEST.matcher(input.strip());
        if (!match.matches()) {
            return Optional.empty();
        }
        var from = RATES.get(match.group(2).toUpperCase(Locale.ROOT));
        var target = match.group(3).toUpperCase(Locale.ROOT);
        var to = RATES.get(target);
        if (from == null || to == null) {
            return Optional.empty();
        }
        var amount = new BigDecimal(match.group(1));
        var converted = amount.multiply(to).divide(from, 2, RoundingMode.HALF_UP);
        return Optional.of(converted.toPlainString() + " " + target + " (demo rates)");
    }

    @Override
    public void cancel(RequestContext context, AgentEmitter emitter) {
        emitter.cancel();
    }
}
