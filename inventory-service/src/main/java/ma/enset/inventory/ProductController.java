package ma.enset.inventory;
import org.springframework.web.bind.annotation.*;import org.springframework.security.access.prepost.PreAuthorize;import org.springframework.web.server.ResponseStatusException;import org.springframework.http.HttpStatus;import jakarta.validation.Valid;import java.util.List;
@RestController @RequestMapping("/api/products") public class ProductController {private final ProductRepository repository;public ProductController(ProductRepository r){repository=r;}
 @GetMapping @PreAuthorize("hasAnyRole('USER','ADMIN')") public List<Product> all(){return repository.findAll();}
 @GetMapping("/{id}") @PreAuthorize("hasAnyRole('USER','ADMIN')") public Product one(@PathVariable Long id){return repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));}
 @PostMapping @ResponseStatus(HttpStatus.CREATED) @PreAuthorize("hasRole('ADMIN')") public Product create(@Valid @RequestBody Product p){p.setId(null);return repository.save(p);}
 @PutMapping("/{id}") @PreAuthorize("hasRole('ADMIN')") public Product update(@PathVariable Long id,@Valid @RequestBody Product p){one(id);p.setId(id);return repository.save(p);}
 @DeleteMapping("/{id}") @ResponseStatus(HttpStatus.NO_CONTENT) @PreAuthorize("hasRole('ADMIN')") public void delete(@PathVariable Long id){repository.delete(one(id));}
}
