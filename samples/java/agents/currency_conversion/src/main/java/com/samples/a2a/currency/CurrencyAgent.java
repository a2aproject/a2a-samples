package com.samples.a2a.currency;

import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.inject.Produces;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;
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
public final class CurrencyAgent implements AgentExecutor {
  /** Illustrative units per USD for reproducible offline conversions. */
  private static final Map<String, BigDecimal> RATES =
      Map.ofEntries(
          Map.entry("USD", BigDecimal.ONE),
          Map.entry("EUR", new BigDecimal("0.90")),
          Map.entry("GBP", new BigDecimal("0.75")));

  /** Shared with Quarkus so the card advertises the configured port. */
  private static final String HTTP_PORT = "quarkus.http.port";

  /** Up to twelve whole digits and two fractional digits. */
  private static final String AMOUNT = "([0-9]{1,12}(?:\\.[0-9]{1,2})?)";

  /** Amount and source currency, also accepted as a partial request. */
  private static final Pattern SOURCE =
      Pattern.compile("(?i)(?:convert +)?" + AMOUNT + " +([a-z]{3})");

  /** Complete request with a named target currency. */
  private static final Pattern REQUEST =
      Pattern.compile(SOURCE.pattern() + " +to +(?<target>[a-z]{3})");

  /**
   * Describe the agent and its local JSON-RPC endpoint.
   *
   * @param port HTTP server port
   * @return the public Agent Card
   */
  @Produces
  @PublicAgentCard
  public AgentCard card(@ConfigProperty(name = HTTP_PORT) final int port) {
    var protocol = TransportProtocol.JSONRPC.asString();
    var endpoint = new AgentInterface(protocol, "http://localhost:" + port);
    var skill =
        AgentSkill.builder()
            .id("convert")
            .name("Convert currencies")
            .description("Convert between USD, EUR and GBP.")
            .tags(List.of("currency", "conversion"))
            .examples(List.of("100 USD to EUR", "Convert 2.50 GBP to USD"))
            .build();
    return AgentCard.builder()
        .name("Currency converter")
        .description("Convert amounts using fixed demonstration rates.")
        .version("1.0.0")
        .supportedInterfaces(List.of(endpoint))
        .capabilities(AgentCapabilities.builder().build())
        .defaultInputModes(List.of("text/plain"))
        .defaultOutputModes(List.of("text/plain"))
        .skills(List.of(skill))
        .build();
  }

  @Override
  public void execute(final RequestContext ctx, final AgentEmitter emitter) {
    emitter.startWork();
    String input = ctx.getUserInput().strip();
    // Use the task history to keep concurrent conversions independent.
    var task = ctx.getTask();
    var history = task == null ? null : task.history();
    if (history != null && input.matches("[a-zA-Z]{3}")) {
      for (int i = history.size() - 1; i >= 0; i--) {
        var message = history.get(i);
        if (message.role() == Message.Role.ROLE_AGENT) {
          var data = message.metadata();
          if (data != null && data.get("source") instanceof String source) {
            input = source + " to " + input;
          }
          break;
        }
      }
    }
    var partial = SOURCE.matcher(input);
    if (partial.matches() && supported(partial.group(2))) {
      var prompt = new TextPart("Which target currency? USD, EUR or GBP?");
      var data = Map.<String, Object>of("source", input);
      emitter.requiresInput(emitter.newAgentMessage(List.of(prompt), data));
      return;
    }
    var result = convert(input);
    if (result.isEmpty()) {
      var prompt =
          new TextPart(
              "Send a complete conversion such as 100 USD to EUR. "
                  + "Use USD, EUR or GBP and up to two decimal places.");
      emitter.requiresInput(emitter.newAgentMessage(List.of(prompt), null));
      return;
    }
    emitter.addArtifact(List.of(new TextPart(result.get())));
    emitter.complete();
  }

  private static boolean supported(final String currency) {
    return RATES.containsKey(currency.toUpperCase(Locale.ROOT));
  }

  static Optional<String> convert(final String input) {
    var match = REQUEST.matcher(input.strip());
    if (!match.matches()) {
      return Optional.empty();
    }
    var from = RATES.get(match.group(2).toUpperCase(Locale.ROOT));
    var target = match.group("target").toUpperCase(Locale.ROOT);
    var to = RATES.get(target);
    if (from == null || to == null) {
      return Optional.empty();
    }
    var amount = new BigDecimal(match.group(1));
    var converted = amount.multiply(to).divide(from, 2, RoundingMode.HALF_UP);
    var text = converted.toPlainString() + " " + target + " (demo rates)";
    return Optional.of(text);
  }

  @Override
  public void cancel(final RequestContext ctx, final AgentEmitter emitter) {
    emitter.cancel();
  }
}
