package ma.enset.orders;
import org.springframework.cloud.openfeign.FeignClient;import org.springframework.web.bind.annotation.*;
@FeignClient(name="inventory-service",url="${inventory.url:http://localhost:8587}") public interface InventoryClient {@GetMapping("/api/products/{id}") ProductView get(@PathVariable("id")Long id);}
