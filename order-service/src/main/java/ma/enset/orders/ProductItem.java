package ma.enset.orders;
import jakarta.persistence.*;import lombok.*;import java.math.BigDecimal;import com.fasterxml.jackson.annotation.JsonIgnore;
@Entity @Data @NoArgsConstructor public class ProductItem {@Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;private Long productId;private int quantity;@Column(precision=19,scale=2) private BigDecimal unitPrice;@ManyToOne @JsonIgnore private Order order;}
