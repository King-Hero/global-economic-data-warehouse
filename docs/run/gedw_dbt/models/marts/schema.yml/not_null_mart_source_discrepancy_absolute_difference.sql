select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
    



select absolute_difference
from "gedw"."marts_marts"."mart_source_discrepancy"
where absolute_difference is null



      
    ) dbt_internal_test