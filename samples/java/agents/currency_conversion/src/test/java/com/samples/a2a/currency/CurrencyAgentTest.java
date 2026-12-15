package com.samples.a2a.currency;

import static io.restassured.RestAssured.given;
import static java.net.HttpURLConnection.HTTP_OK;
import static org.junit.jupiter.api.Assertions.assertEquals;

import io.quarkus.test.junit.QuarkusTest;
import io.restassured.path.json.JsonPath;
import java.util.UUID;
import org.junit.jupiter.api.Test;

@QuarkusTest
class CurrencyAgentTest {
  /** Task state in a SendMessage response. */
  private static final String STATE = "result.task.status.state";

  /** Text of the conversion result. */
  private static final String TEXT = "result.task.artifacts[0].parts[0].text";

  @Test
  void asksForTargetAndResumesSameTask() {
    var pending = send("100 USD", null);
    assertEquals("TASK_STATE_INPUT_REQUIRED", pending.getString(STATE));

    var completed = send("EUR", pending);
    var id = pending.getString("result.task.id");
    assertEquals(id, completed.getString("result.task.id"));
    assertEquals("TASK_STATE_COMPLETED", completed.getString(STATE));
    assertEquals("90.00 EUR (demo rates)", completed.getString(TEXT));
  }

  @Test
  void convertsAndRoundsOnce() {
    var result = send("Convert 2.50 gbp to usd", null);
    assertEquals("3.33 USD (demo rates)", result.getString(TEXT));
  }

  @Test
  void requestsCorrectionForUnsupportedCurrency() {
    var result = send("1 EUR to XYZ", null);
    assertEquals("TASK_STATE_INPUT_REQUIRED", result.getString(STATE));
  }

  private JsonPath send(final String text, final JsonPath previous) {
    String ids =
        previous == null
            ? ""
            : """
            "taskId":"%s", "contextId":"%s",
            """
                .formatted(
                    previous.getString("result.task.id"),
                    previous.getString("result.task.contextId"));
    return given()
        .contentType("application/json")
        .header("A2A-Version", "1.0")
        .body(
            """
            {"jsonrpc":"2.0","id":1,"method":"SendMessage",
             "params":{"message":{
              %s "messageId":"%s","role":"ROLE_USER",
              "parts":[{"text":"%s"}]
            }}}
            """
                .formatted(ids, UUID.randomUUID(), text))
        .post("/")
        .then()
        .statusCode(HTTP_OK)
        .extract()
        .jsonPath();
  }
}
