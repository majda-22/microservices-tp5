package ma.enset.orders;
import jakarta.persistence.*;import lombok.*;import java.time.Instant;import java.util.*;
@Entity @Table(name="orders") @Data @NoArgsConstructor public class Order {@Id @GeneratedValue(strategy=GenerationType.IDENTITY) private Long id;private Instant date;@Enumerated(EnumType.STRING) private OrderState state;@OneToMany(mappedBy="order",cascade=CascadeType.ALL,fetch=FetchType.EAGER) private List<ProductItem> items=new ArrayList<>();}
