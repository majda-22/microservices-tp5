package ma.enset.inventory;
import org.springframework.boot.SpringApplication;import org.springframework.boot.autoconfigure.SpringBootApplication;
@SpringBootApplication(scanBasePackages={"ma.enset.inventory","ma.enset.security"}) public class InventoryApplication {public static void main(String[] args){SpringApplication.run(InventoryApplication.class,args);}}
