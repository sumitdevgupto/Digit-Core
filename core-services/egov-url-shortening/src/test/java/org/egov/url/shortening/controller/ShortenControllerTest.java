package org.egov.url.shortening.controller;

import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.egov.tracer.model.CustomException;
import org.egov.url.shortening.model.ShortenRequest;
import org.egov.url.shortening.producer.Producer;
import org.egov.url.shortening.repository.URLRepository;
import org.egov.url.shortening.service.URLConverterService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.Mock;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.client.RestTemplate;

import org.slf4j.LoggerFactory;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;



class ShortenControllerTest {

    @Autowired
    private ShortenController shortenController;

    @Mock
    private MockMvc mockMvc;
    @Mock
    private URLConverterService urlConverterService;


    /**
     * A request header carries an auth token. Before this test the controller
     * logged the whole bound header map at INFO, so the token value reached the
     * application log on every call. The value below is a fixed placeholder with
     * no entropy in it: what is asserted is that it does not appear in the log,
     * so it must be recognisable rather than realistic.
     */
    private static final String HEADER_VALUE_THAT_MUST_NOT_BE_LOGGED =
            "HEADER-VALUE-THAT-MUST-NOT-BE-LOGGED";

    @Test
    @DisplayName("Only the tenantid header value reaches the log")
    void shortenUrl_doesNotLogHeaderValuesOtherThanTenantId() throws Exception {
        ListAppender<ILoggingEvent> appender = new ListAppender<>();
        appender.start();
        Logger controllerLog = (Logger) LoggerFactory.getLogger(ShortenController.class);
        controllerLog.addAppender(appender);
        try {
            URLConverterService service = mock(URLConverterService.class);
            when(service.shortenURL(any(), any(), any())).thenReturn("https://example.org/s/1");

            ShortenController controller = new ShortenController(service);
            ReflectionTestUtils.setField(controller, "multiInstance", Boolean.FALSE);
            ReflectionTestUtils.setField(controller, "stateTenantId", "statelevel");

            ShortenRequest shortenRequest = new ShortenRequest();
            shortenRequest.setUrl("https://example.org/example");

            Map<String, String> headers = new LinkedHashMap<>();
            headers.put("tenantid", "statelevel.city");
            headers.put("auth-token", HEADER_VALUE_THAT_MUST_NOT_BE_LOGGED);

            controller.shortenUrl(shortenRequest, headers);

            String logged = appender.list.stream()
                    .map(ILoggingEvent::getFormattedMessage)
                    .collect(Collectors.joining(System.lineSeparator()));

            assertFalse(logged.contains(HEADER_VALUE_THAT_MUST_NOT_BE_LOGGED),
                    "a header value other than tenantid reached the log: " + logged);
            assertTrue(logged.contains("statelevel.city"),
                    "the tenantid was not logged: " + logged);
        } finally {
            controllerLog.detachAppender(appender);
        }
    }

    @Test
    @DisplayName("A request with no tenantid header still logs without raising")
    void shortenUrl_withNoTenantIdHeader_doesNotRaise() throws Exception {
        URLConverterService service = mock(URLConverterService.class);
        when(service.shortenURL(any(), any(), any())).thenReturn("https://example.org/s/2");

        ShortenController controller = new ShortenController(service);
        ReflectionTestUtils.setField(controller, "multiInstance", Boolean.FALSE);
        ReflectionTestUtils.setField(controller, "stateTenantId", "statelevel");

        ShortenRequest shortenRequest = new ShortenRequest();
        shortenRequest.setUrl("https://example.org/example");

        // No tenantid at all: the log statement reads a key that is not there.
        Map<String, String> headers = new LinkedHashMap<>();
        headers.put("accept", "application/json");

        controller.shortenUrl(shortenRequest, headers);
    }

    @Test
    @DisplayName("Should throws an exception when the id is invalid")
    public void testRedirectUrlWhenIdIsInvalidThenThrowsException() {
        assertThrows(Exception.class, () -> {
            shortenController.redirectUrl("invalidId", null);
        });
    }



    @Test
    void ShortenUrlSetUrl() throws Exception {
        ArrayList<URLRepository> urlRepositories = new ArrayList<>();
        ObjectMapper objectMapper = new ObjectMapper();
        RestTemplate restTemplate = mock(RestTemplate.class);
        ShortenController shortenController = new ShortenController(
                new URLConverterService(urlRepositories, objectMapper, restTemplate, new Producer()));
        ShortenRequest shortenRequest = new ShortenRequest();
        shortenRequest.setUrl("https://example.org/example");

    }

//    @Test
//    void testShortenUrlpostSucess() throws Exception {
//
//        ArrayList<URLRepository> urlRepositories = new ArrayList<>();
//        ObjectMapper objectMapper = new ObjectMapper();
//        RestTemplate restTemplate = mock(RestTemplate.class);
//        ShortenController shortenController = new ShortenController(
//                new URLConverterService(urlRepositories, objectMapper, restTemplate, new Producer()));
//
//        ShortenRequest shortenRequest = new ShortenRequest();
//        shortenRequest.setUrl("Shortening {}");
//        assertThrows(CustomException.class, () -> shortenController.shortenUrl(shortenRequest));
//    }
}

