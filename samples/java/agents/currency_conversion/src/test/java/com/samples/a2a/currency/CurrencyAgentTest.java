package com.samples.a2a.currency;

import java.util.UUID;

import io.quarkus.test.junit.QuarkusTest;
import io.restassured.path.json.JsonPath;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.junit.jupiter.api.Assertions.assertEquals;

@QuarkusTest
class CurrencyAgentTest {
    @Test
    void asksForTargetAndResumesSameTask() {
        var pending = send("100 USD", null);
        assertEquals("TASK_STATE_INPUT_REQUIRED", pending.getString("result.task.status.state"));

        var completed = send("EUR", pending);
        assertEquals(pending.getString("result.task.id"), completed.getString("result.task.id"));
        assertEquals("TASK_STATE_COMPLETED", completed.getString("result.task.status.state"));
        assertEquals("90.00 EUR (demo rates)", completed.getString("result.task.artifacts[0].parts[0].text"));
    }

    @Test
    void convertsAndRoundsOnce() {
        var result = send("Convert 2.50 gbp to usd", null);
        assertEquals("3.33 USD (demo rates)", result.getString("result.task.artifacts[0].parts[0].text"));
    }

    @Test
    void requestsCorrectionForUnsupportedCurrency() {
        assertEquals("TASK_STATE_INPUT_REQUIRED", send("1 EUR to XYZ", null).getString("result.task.status.state"));
    }

    private JsonPath send(String text, JsonPath previous) {
        String ids = previous == null ? "" : """
                "taskId":"%s", "contextId":"%s",
                """.formatted(previous.getString("result.task.id"), previous.getString("result.task.contextId"));
        return given().contentType("application/json").header("A2A-Version", "1.0")
                .body("""
                        {"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{
                          %s "messageId":"%s","role":"ROLE_USER","parts":[{"text":"%s"}]
                        }}}
                        """.formatted(ids, UUID.randomUUID(), text))
                .post("/").then().statusCode(200).extract().jsonPath();
    }
}
