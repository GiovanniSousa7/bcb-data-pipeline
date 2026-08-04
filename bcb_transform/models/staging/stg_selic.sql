with fonte as (

    select * from {{ source('bcb_raw', 'taxa_selic_diaria') }}

),

renomeado as (

    select
        date_parse(data, '%d/%m/%Y') as data_referencia,
        cast(replace(valor, ',', '.') as double) as selic_taxa

    from fonte

)

select * from renomeado
