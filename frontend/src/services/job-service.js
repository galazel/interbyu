import axios from "axios";

export async function getAllJobs({query}) {
    return await axios.get(
        "https://api.openwebninja.com/jsearch/search-v2",
        {
            headers: {
                "X-API-Key": import.meta.env.VITE_JSEARCH_API_KEY,
            },
            params:{
                query: "developer jobs in chicago"
            }
        }
    );
}