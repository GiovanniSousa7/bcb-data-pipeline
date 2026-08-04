with fonte as (

    select * from {{ source('bcb_raw', 'ipca_mensal') }}

),

renomeado as (

    select
        date_parse(data, '%d/%m/%Y') as data_referencia,
        cast(replace(valor, ',', '.') as double) as ipca_variacao_mensal

    from fonte

)

select * from renomeado
