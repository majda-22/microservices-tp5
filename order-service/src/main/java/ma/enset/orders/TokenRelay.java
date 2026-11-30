package ma.enset.orders;
import org.springframework.stereotype.Component;import org.springframework.security.core.context.SecurityContextHolder;import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;import feign.*;
@Component public class TokenRelay implements RequestInterceptor {public void apply(RequestTemplate template){if(SecurityContextHolder.getContext().getAuthentication() instanceof JwtAuthenticationToken auth)template.header("Authorization","Bearer "+auth.getToken().getTokenValue());}}
