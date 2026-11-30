package ma.enset.orders;
import org.springframework.boot.SpringApplication;import org.springframework.boot.autoconfigure.SpringBootApplication;import org.springframework.cloud.openfeign.EnableFeignClients;
@SpringBootApplication(scanBasePackages={"ma.enset.orders","ma.enset.security"}) @EnableFeignClients public class OrderApplication {public static void main(String[] args){SpringApplication.run(OrderApplication.class,args);}}
