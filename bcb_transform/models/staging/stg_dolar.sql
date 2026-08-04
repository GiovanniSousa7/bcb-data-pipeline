with fonte as (

    select * from {{ source('bcb_raw', 'dolar_comercial_venda') }}

),

renomeado as (

    select
        date_parse(data, '%d/%m/%Y') as data_referencia,
        cast(replace(valor, ',', '.') as double) as dolar_venda

    from fonte

)

select * from renomeado
