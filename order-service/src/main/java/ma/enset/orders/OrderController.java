package ma.enset.orders;
import org.springframework.web.bind.annotation.*;import org.springframework.security.access.prepost.PreAuthorize;import org.springframework.web.server.ResponseStatusException;import org.springframework.http.HttpStatus;import java.math.BigDecimal;import java.util.*;
@RestController @RequestMapping("/api/orders") @PreAuthorize("hasRole('USER')") public class OrderController {
 private final OrderRepository repository;private final InventoryClient inventory;public OrderController(OrderRepository r,InventoryClient i){repository=r;inventory=i;}
 private BigDecimal total(Order o){return o.getItems().stream().map(i->i.getUnitPrice().multiply(BigDecimal.valueOf(i.getQuantity()))).reduce(BigDecimal.ZERO,BigDecimal::add);}
 @GetMapping public List<Map<String,Object>> all(){return repository.findAll().stream().map(o->Map.<String,Object>of("id",o.getId(),"date",o.getDate(),"state",o.getState(),"itemCount",o.getItems().size(),"total",total(o))).toList();}
 @GetMapping("/{id}") public Map<String,Object> one(@PathVariable Long id){Order o=repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));var items=o.getItems().stream().map(i->Map.<String,Object>of("product",inventory.get(i.getProductId()),"quantity",i.getQuantity(),"unitPrice",i.getUnitPrice(),"lineTotal",i.getUnitPrice().multiply(BigDecimal.valueOf(i.getQuantity())))).toList();return Map.of("id",o.getId(),"date",o.getDate(),"state",o.getState(),"items",items,"total",total(o));}
}
