package ma.enset.orders;
import org.springframework.web.bind.annotation.*;import org.springframework.http.*;import feign.FeignException;
@RestControllerAdvice public class RemoteErrors {@ExceptionHandler(FeignException.class) public ProblemDetail remote(FeignException e){return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_GATEWAY,"Consultation du catalogue impossible (HTTP "+e.status()+")");}}
