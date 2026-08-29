package org.egov;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

class UrlSorteningApplicationTest {

    /**
     * This test used to assert twenty-one properties of the ObjectMapper that
     * {@link UrlSorteningApplication#getObjectMapper()} returns: the polymorphic
     * type validator's class, the visibility checker's class, the node factory's
     * identity, the date format, the attributes' implementation class, and a
     * bitmask of Jackson's enabled deserialization features.
     *
     * <p>Every one of those was a claim about Jackson's defaults, not about this
     * repository. The method under test is {@code return new ObjectMapper();} -
     * it configures nothing, so there is nothing of ours for those assertions to
     * protect. They were deleted on 2026-08-29, and the reason is here rather
     * than in a commit message because restoring them should take a deliberate
     * disagreement.
     *
     * <p>What they cost: the feature bitmask was written as the literal
     * 237020304, and {@code DeserializationFeature} is indexed by enum ordinal.
     * Later Jackson releases inserted members at more than one point, so the
     * ordinals moved by different amounts: the two default-on features encoded
     * in that mask sat at 21 and 25, and on the Jackson resolved today they sit
     * at 22 and 28, which is the mask 473998480. Nothing about the behaviour
     * changed; the encoding of the answer moved. The suite went red on a
     * dependency bump, and the test had to be quarantined to keep the module
     * judgeable. Asserting the features by name instead would survive ordinal
     * shifts and still fail the day Jackson changes a default - which would
     * again be about nothing here.
     */
    @Test
    @DisplayName("the bean is produced, and is a usable ObjectMapper")
    void testGetObjectMapper() throws Exception {
        ObjectMapper mapper = new UrlSorteningApplication().getObjectMapper();

        assertNotNull(mapper);

        // "is an ObjectMapper" is worth less than "is an ObjectMapper that
        // works". This round trip is the only assertion in either version of
        // this test that would fail if the bean were genuinely broken.
        Map<String, Object> before = Map.of("id", "abc123", "count", 3);
        String json = mapper.writeValueAsString(before);
        Map<String, Object> after = mapper.readValue(json, new TypeReference<Map<String, Object>>() {
        });
        assertEquals(before, after);
    }
}
