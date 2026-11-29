package ma.enset.security;
import org.springframework.web.bind.annotation.*;import org.springframework.security.core.Authentication;import java.util.Map;
@RestController public class IdentityController {@GetMapping("/api/me") public Map<String,Object> me(Authentication auth){return Map.of("username",auth.getName(),"authorities",auth.getAuthorities().stream().map(Object::toString).toList());}}
