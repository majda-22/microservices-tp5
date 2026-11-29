package ma.enset.inventory;
import jakarta.persistence.*;import jakarta.validation.constraints.*;import lombok.*;import java.math.BigDecimal;
@Entity @Data @NoArgsConstructor @AllArgsConstructor public class Product {@Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;@NotBlank @Size(max=160) private String name;@NotNull @DecimalMin("0.00") private BigDecimal price;@Min(0) private int quantity;}
